"""Compare two local HTML builds without network access."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = dict(title='', h1='', description='', canonical='', noindex=False)
        self.active = None

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag in ('title', 'h1'):
            self.active = tag
        if tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.fields['canonical'] = a.get('href', '').strip()
        if tag == 'meta':
            name = a.get('name', '').lower()
            content = a.get('content', '').strip()
            if name == 'description':
                self.fields[name] = content
            if name in ('robots', 'googlebot', 'yandex'):
                if re.search(r'(?:^|[,\s])(noindex|none)(?:$|[,\s])', content.lower()):
                    self.fields['noindex'] = True

    def handle_endtag(self, tag):
        if tag == self.active:
            self.active = None

    def handle_data(self, data):
        if self.active:
            self.fields[self.active] += data


def scan(root):
    root = Path(root).resolve(strict=True)
    pages = {}
    for file in sorted(root.rglob('*')):
        if file.suffix.lower() not in ('.html', '.htm') or not file.is_file():
            continue
        if not file.resolve().is_relative_to(root):
            raise ValueError('External link in build')
        page = Page()
        page.feed(file.read_text(encoding='utf-8-sig'))
        page.close()
        pages[file.relative_to(root).as_posix()] = {
            k: v.strip() if isinstance(v, str) else v for k, v in page.fields.items()
        }
    if not pages:
        raise ValueError(f'No HTML found in {root}')
    return pages


def compare(before, after):
    for path in sorted(before.keys() | after.keys()):
        if path not in after:
            yield path, 'error', 'page_removed'
            continue
        old, new = before.get(path, {}), after[path]
        if new['noindex'] and not old.get('noindex'):
            yield path, 'error', 'new_noindex'
        for key in ('title', 'h1', 'description', 'canonical'):
            if not new[key] and (old.get(key) or not old):
                yield path, 'error' if key == 'title' else 'review', 'missing_' + key
        if old.get('canonical') and new['canonical'] and old['canonical'] != new['canonical']:
            yield path, 'review', 'canonical_changed'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        before, after = scan(args.before), scan(args.after)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    rows = [dict(path=p, severity=s, issue=i) for p, s, i in compare(before, after)]
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for row in rows:
            print('{severity}: {path}  {issue}'.format(**row))
        print(f'{len(before)} -> {len(after)} pages, {len(rows)} findings')
    return int(any(row['severity'] == 'error' for row in rows))


if __name__ == '__main__':
    raise SystemExit(main())
