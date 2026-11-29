import http.client
import json
import threading
import unittest
from http.server import HTTPServer
from urllib.parse import urlencode

from src.server import ShortenerRequestHandler
from src.shortener import URLShortener


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.original_shortener = ShortenerRequestHandler.shortener
        ShortenerRequestHandler.shortener = URLShortener()
        self.server = HTTPServer(("127.0.0.1", 0), ShortenerRequestHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        ShortenerRequestHandler.shortener = self.original_shortener

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read()
        connection.close()
        return result

    def test_home_form_shortens_and_redirects(self):
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        self.assertIn(b'<form method="post" action="/">', body)

        original_url = "http://a"
        status, _, body = self.request(
            "POST",
            "/",
            urlencode({"url": original_url}),
            {"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 200)
        self.assertIn(b'href="/r/0"', body)

        status, headers, body = self.request("GET", "/r/0")
        self.assertEqual(status, 302)
        self.assertEqual(dict(headers)["Location"], original_url)
        self.assertEqual(body, b"")

    def test_table_shows_chains_and_hash_calculations(self):
        for url in ("http://a", "http://i"):
            self.request(
                "POST",
                "/",
                urlencode({"url": url}),
                {"Content-Type": "application/x-www-form-urlencoded"},
            )

        status, _, body = self.request("GET", "/table")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("버킷 수: 8 · URL 수: 2", page)
        self.assertEqual(page.count("체인 길이:"), 8)
        self.assertIn("체인 길이: 2", page)
        self.assertIn("http://a", page)
        self.assertIn("짧은 코드", page)
        self.assertIn('href="/r/0"', page)
        self.assertIn("&rarr;", page)
        self.assertIn("→ NULL", page)
        self.assertIn('<span class="empty">NULL</span>', page)
        self.assertIn("호너 해시 계산 과정", page)
        self.assertIn("U+0068", page)

    def test_json_api_and_code_error_statuses(self):
        status, _, body = self.request(
            "POST",
            "/shorten",
            "{",
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 400)
        self.assertIn("error", json.loads(body))

        request_body = json.dumps({"url": "https://example.test/path"})
        status, _, body = self.request(
            "POST",
            "/shorten",
            request_body,
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body), {"code": "0", "short_url": "/r/0"})

        status, _, _ = self.request(
            "POST",
            "/shorten",
            request_body,
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(self.request("GET", "/r/%25")[0], 400)
        self.assertEqual(self.request("GET", "/r/1")[0], 404)


if __name__ == "__main__":
    unittest.main()
