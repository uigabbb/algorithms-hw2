import unittest

from src.shortener import URLShortener


class URLShortenerTests(unittest.TestCase):
    table_types = ("chaining", "linear_probing")

    def test_reuses_code_for_same_url_and_issues_distinct_codes(self):
        for table_type in self.table_types:
            with self.subTest(table_type=table_type):
                shortener = URLShortener(table_type=table_type)
                first_url = "https://example.com/a"
                second_url = "https://example.com/b"

                first_code = shortener.shorten(first_url)
                self.assertEqual(first_code, "0")
                self.assertEqual(shortener.shorten(first_url), first_code)

                second_code = shortener.shorten(second_url)
                self.assertEqual(second_code, "1")
                self.assertNotEqual(second_code, first_code)

    def test_expand_returns_original_url_and_rejects_unknown_code(self):
        for table_type in self.table_types:
            with self.subTest(table_type=table_type):
                shortener = URLShortener(table_type=table_type)
                url = "https://example.com/path?query=value"
                code = shortener.shorten(url)

                self.assertEqual(shortener.expand(code), url)
                with self.assertRaises(KeyError):
                    shortener.expand("z")

    def test_rejects_invalid_urls(self):
        invalid_urls = (
            "ftp://example.com/file",
            "https:///missing-host",
            "https://example.com/has a space",
            "https://example.com/" + "a" * 2029,
        )

        for table_type in self.table_types:
            for url in invalid_urls:
                with self.subTest(table_type=table_type, url=url[:40]):
                    shortener = URLShortener(table_type=table_type)
                    with self.assertRaises(ValueError):
                        shortener.shorten(url)

    def test_accepts_http_and_max_length_url(self):
        valid_urls = (
            "http://example.com",
            "https://example.com/" + "a" * 2028,
        )

        for table_type in self.table_types:
            for url in valid_urls:
                with self.subTest(table_type=table_type, url=url[:40]):
                    shortener = URLShortener(table_type=table_type)
                    code = shortener.shorten(url)
                    self.assertEqual(shortener.expand(code), url)

    def test_default_backend_remains_compatible(self):
        shortener = URLShortener()
        url = "https://example.com/default"

        code = shortener.shorten(url)
        self.assertEqual(shortener.expand(code), url)
    def test_rejects_unknown_table_type(self):
        with self.assertRaises(ValueError):
            URLShortener(table_type="cuckoo")

if __name__ == "__main__":
    unittest.main()
