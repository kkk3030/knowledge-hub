import unittest
from unittest.mock import patch
from datetime import datetime, timezone
import main

SOURCE = dict(id='a', name='テスト', category='開発', enabled=True)
RSS = b'<rss version="2.0"><channel><item><title>AI</title><link>https://example.org/a</link></item></channel></rss>'


class Tests(unittest.TestCase):
    def test_atom(self):
        atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>v1</title><link href="https://github.com/a/b/releases/tag/v1"/></entry></feed>'
        row = main.parse(dict(SOURCE, repository='a/b'), atom, datetime.now(timezone.utc))[0][1]
        self.assertEqual(row['title'], 'v1')
        self.assertIsNone(row['published_at'])

    def test_partial(self):
        with patch('main.fetch', side_effect=[RSS, RSS, OSError()]):
            rows, status = main.collect([SOURCE]*3)
        self.assertTrue(status['partial'])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['tags'], ['AI'])

    def test_failure(self):
        with patch('main.fetch', side_effect=OSError()), self.assertRaises(RuntimeError):
            main.collect([SOURCE])

    def test_url(self):
        for url in ['javascript:alert(1)', 'https://usr:pass@example.org']:
            with self.assertRaises(ValueError):
                main.canonical(url)
