import unittest

from src.shortener import URLShortener


class URLShortenerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = URLShortener()

    def test_reuses_code_for_same_url_and_issues_distinct_codes(self):
        first_url = "https://example.com/a"
        second_url = "https://example.com/b"

        first_code = self.shortener.shorten(first_url)
        self.assertEqual(first_code, "0")
        self.assertEqual(self.shortener.shorten(first_url), first_code)

        second_code = self.shortener.shorten(second_url)
        self.assertEqual(second_code, "1")
        self.assertNotEqual(second_code, first_code)

    def test_expand_returns_original_url_and_rejects_unknown_code(self):
        url = "https://example.com/path?query=value"
        code = self.shortener.shorten(url)

        self.assertEqual(self.shortener.expand(code), url)
        with self.assertRaises(KeyError):
            self.shortener.expand("z")

    def test_rejects_invalid_urls(self):
        invalid_urls = (
            "ftp://example.com/file",
            "https:///missing-host",
            "https://example.com/has a space",
            "https://example.com/" + "a" * 2029,
        )

        for url in invalid_urls:
            with self.subTest(url=url[:40]):
                with self.assertRaises(ValueError):
                    self.shortener.shorten(url)

    def test_accepts_http_and_max_length_url(self):
        valid_urls = (
            "http://example.com",
            "https://example.com/" + "a" * 2028,
        )

        for url in valid_urls:
            with self.subTest(url=url[:40]):
                code = self.shortener.shorten(url)
                self.assertEqual(self.shortener.expand(code), url)


if __name__ == "__main__":
    unittest.main()
