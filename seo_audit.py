"""Static HTML audit. No page scripts are executed."""
from collections import defaultdict
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree as ET
from seo_diff import Page


class Extras(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.blocks = []
        self.current = None
        self.base = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base' and a.get('href') and not self.base:
            self.base = a['href']
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag == 'script' and (a.get('type') or '').lower().strip() == 'application/ld+json':
            self.current = ''

    def handle_data(self, data):
        if self.current is not None:
            self.current += data

    def handle_endtag(self, tag):
        if tag == 'script' and self.current is not None:
            self.blocks.append(self.current)
            self.current = None


def inspect_html(text):
    p, extra = Page(), Extras()
    for parser in (p, extra):
        parser.feed(text)
        parser.close()
    fields = {k: ' '.join(v.split()) if isinstance(v, str) else v for k, v in p.fields.items()}
    return fields, extra


def issues(pages):
    groups = defaultdict(list)
    for path, (fields, extra) in pages.items():
        for key in ('title', 'description', 'canonical', 'h1'):
            if not fields[key]:
                yield path, 'error' if key == 'title' else 'review', 'missing_' + key
            elif key in ('title', 'description'):
                groups[key, fields[key].casefold()].append(path)
        if fields['noindex']:
            yield path, 'review', 'noindex'
        for i, block in enumerate(extra.blocks, 1):
            try:
                obj = json.loads(block)
            except (ValueError, RecursionError):
                yield path, 'error', f'invalid_json_ld #{i}'
                continue
            items = obj if isinstance(obj, list) else [obj]
            if not items or any(not isinstance(x, dict) or not (x.get('@type') or x.get('@graph')) for x in items):
                yield path, 'review', f'check_json_ld_type #{i}'
    for (key, _), paths in groups.items():
        for path in paths[1:]:
            yield path, 'review', f'duplicate_{key} = {paths[0]}'


def resource(name, text):
    if name == 'robots.txt':
        lines = [line.partition('#')[0].strip().lower() for line in text.splitlines()]
        if not any(x.startswith('user-agent:') for x in lines):
            yield name, 'review', 'no_user_agent'
        if any(''.join(x.split()) == 'disallow:/' for x in lines):
            yield name, 'review', 'check_disallow_root'
    else:
        try:
            if '<!DOCTYPE' in text.upper():
                raise ValueError()
            root = ET.fromstring(text)
            if root.tag.split('}')[-1] not in ('urlset', 'sitemapindex'):
                raise ValueError()
            locs = list(root.iterfind('.//{*}loc'))
            if not locs or any(urlsplit((x.text or '').strip()).scheme not in ('http', 'https')
                                or not urlsplit((x.text or '').strip()).hostname for x in locs):
                yield name, 'review', 'check_sitemap_locations'
        except (ET.ParseError, ValueError):
            yield name, 'error', 'invalid_sitemap'


def local(folder):
    root = Path(folder).resolve(strict=True)
    files = {}
    for f in sorted(root.rglob('*')):
        if f.is_file() and f.resolve().is_relative_to(root):
            files[f.relative_to(root).as_posix()] = f
    pages = {k: inspect_html(f.read_text(encoding='utf-8-sig')) for k, f in files.items()
             if f.suffix.lower() in ('.html', '.htm')}
    if not pages:
        raise ValueError('No HTML found')
    rows = list(issues(pages))
    for path, (_, extra) in pages.items():
        base = urljoin('https://build.invalid/' + path, extra.base)
        for link in sorted(set(extra.links)):
            dest = urlsplit(urljoin(base, link))
            if dest.netloc != 'build.invalid' or dest.scheme != 'https':
                continue
            key = unquote(dest.path).strip('/')
            if not any(k in files for k in (key, key + '.html', (key + '/index.html').lstrip('/'))):
                rows.append((path, 'review', 'unresolved_link ' + dest.path))
    for name in ('robots.txt', 'sitemap.xml'):
        if name in files:
            rows.extend(resource(name, files[name].read_text(encoding='utf-8-sig')))
        else:
            rows.append((name, 'review', 'not_in_export'))
    return rows, len(pages)
