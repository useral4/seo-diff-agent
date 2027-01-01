from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from seo_audit import inspect_html, issues, resource, local
from seo_live import target, live
from seo_report import report


class Audit(TestCase):
    def test_duplicates(self):
        page = inspect_html('<title>A</title><meta name="description" content="Hello">')
        found = list(issues({'a': page, 'b': page}))
        self.assertIn(('b', 'review', 'duplicate_title = a'), found)
        self.assertIn(('b', 'review', 'duplicate_description = a'), found)

    def test_markup(self):
        for data, expected in [('bad', 'invalid_json_ld'), ('{}', 'check_json_ld_type'),
                               ('{"@type":"Article"}', None)]:
            p = inspect_html(f'<script type="application/ld+json">{data}</script>')
            codes = [k.split()[0] for _, _, k in issues({'a': p}) if 'json_ld' in k]
            self.assertEqual(codes, [expected] if expected else [])

    def test_robots(self):
        self.assertEqual(len(list(resource('robots.txt', 'User-agent: *\nDisallow: /'))), 1)

    def test_sitemap(self):
        self.assertTrue(list(resource('sitemap.xml', '<html/>')))
        self.assertFalse(list(resource('sitemap.xml', '<urlset><url><loc>https://x.org</loc></url></urlset>')))

    def test_links(self):
        with TemporaryDirectory() as tmp:
            Path(tmp, 'index.html').write_text('<a href="/abc">a</a><a href="/">b</a>')
            rows, n = local(tmp)
            self.assertEqual(n, 1)
            self.assertEqual([x[-1] for x in rows if 'unresolved' in x[-1]], ['unresolved_link /abc'])

    def test_escape(self):
        out = report([dict(path='<img>', issue='<script>bad', severity='review')], 'demo')
        self.assertNotIn('<img>', out)
        self.assertNotIn('<script>bad', out)

    def test_scope(self):
        for url in ['https://other.org', 'http://x.org/', 'https://x.org/?a=b', 'https://a@x.org/']:
            with self.assertRaises(ValueError):
                target(url, 'x.org')

    @patch('seo_live.time.sleep')
    def simulate(self, links, sleep):
        def get(host, path):
            if path == '/robots.txt':
                return 200, None, 'text/plain', 'User-agent: *\nDisallow: /private'
            if path == '/sitemap.xml':
                return 404, None, 'text/plain', ''
            return links[path]
        return live('https://x.org/', 4, get)[0]

    def test_404(self):
        rows = self.simulate({'/': (200, None, 'text/html', '<a href="/oops">'),
                              '/oops': (404, None, '', '')})
        self.assertIn(('/oops', 'error', 'http_404 via /'), rows)

    def test_loop(self):
        self.assertIn(('/', 'error', 'redirect_loop_or_limit'),
                      self.simulate({'/': (301, '/a', '', ''), '/a': (302, '/', '', '')}))

    def test_exclusion(self):
        rows = self.simulate({'/': (200, None, 'text/html', '<a href="/private">')})
        self.assertIn(('/private', 'unknown', 'robots_excluded'), rows)

    def test_offsite(self):
        rows = self.simulate({'/': (301, 'https://other.org/', '', '')})
        self.assertTrue(any(x[1] == 'unknown' for x in rows))

