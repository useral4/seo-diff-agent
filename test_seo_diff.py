import unittest
from tempfile import TemporaryDirectory
from seo_diff import compare, scan, Page


class Tests(unittest.TestCase):
    def test_examples(self):
        rows = list(compare(scan('examples/before'), scan('examples/after')))
        self.assertEqual([r[2] for r in rows], ['new_noindex', 'missing_title', 'canonical_changed'])

    def test_same(self):
        pages = scan('examples/after')
        self.assertFalse(list(compare(pages, pages)))

    def test_removed(self):
        self.assertEqual(list(compare({'a': {}}, {})), [('a', 'error', 'page_removed')])

    def test_parser(self):
        p = Page()
        p.feed('<META NAME="Googlebot" content="follow, NOINDEX"><h1>A<b>B</b></h1>')
        self.assertTrue(p.fields['noindex'])
        self.assertEqual(p.fields['h1'], 'AB')

    def test_empty(self):
        with TemporaryDirectory() as folder, self.assertRaises(ValueError):
            scan(folder)
