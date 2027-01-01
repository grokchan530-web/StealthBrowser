import argparse
import unittest

from privacy import destination, proxy_address


class Inputs(unittest.TestCase):
    def test_https_default(self):
        self.assertEqual(destination('example.org/page').toString(), 'https://example.org/page')
        self.assertEqual(destination('localhost:9000').port(), 9000)

    def test_search(self):
        self.assertEqual(destination('a + b&c').toEncoded().data(),
                         b'https://www.google.com/search?q=a+%2B+b%26c')

    def test_unsafe_input(self):
        for text in ['file:///tmp/x', 'javascript:alert(1)', 'data:text/html,test',
                     'https://name:password@site.test', 'https://', '']:
            with self.subTest(text=text), self.assertRaises(ValueError):
                destination(text)

    def test_proxy(self):
        self.assertEqual(proxy_address('http://localhost:1234'), 'http://localhost:1234')
        self.assertEqual(proxy_address('http://[::1]:8080'), 'http://[::1]:8080')
        for text in ['http://a:100,direct://', 'http://user:pass@host:80',
                     'http://proxy:70000', 'http://proxy:80 --no-sandbox',
                     'http://a b:80', 'https://host:123']:
            with self.subTest(text=text), self.assertRaises(argparse.ArgumentTypeError):
                proxy_address(text)
