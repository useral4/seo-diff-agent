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
    from seo_audit import local
    from seo_live import live
    from seo_report import report
    parser = argparse.ArgumentParser(description='Compare builds or audit one HTML export / HTTPS site.')
    parser.add_argument('folders', nargs='*')
    parser.add_argument('--audit')
    parser.add_argument('--live')
    parser.add_argument('--limit', type=int, default=5, choices=range(1, 51), metavar='1..50')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--html', type=Path)
    args = parser.parse_args()
    if sum(map(bool, (args.audit, args.live, args.folders))) != 1:
        parser.error('Choose BEFORE AFTER, --audit DIR or --live URL')
    try:
        if args.audit:
            raw, count = local(args.audit)
            summary = f'{count} HTML pages'
        elif args.live:
            raw, count = live(args.live, args.limit)
            summary = f'{count} HTTPS pages'
        else:
            if len(args.folders) != 2:
                parser.error('Expected BEFORE AFTER')
            before, after = map(scan, args.folders)
            raw = compare(before, after)
            summary = f'{len(before)} -> {len(after)} pages'
        rows = [dict(path=p, severity=s, issue=i) for p, s, i in raw]
        if args.html:
            with args.html.open('x', encoding='utf8') as out:
                out.write(report(rows, summary))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        import sys
        sys.stdout.reconfigure(errors='replace')
        for row in rows:
            print('{severity}: {path}  {issue}'.format(**row))
        print(f'{summary}, {len(rows)} findings')
    if any(row['severity'] == 'error' for row in rows):
        return 1
    return 3 if any(row['severity'] == 'unknown' for row in rows) else 0


if __name__ == '__main__':
    raise SystemExit(main())


