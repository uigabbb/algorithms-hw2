"""표준 라이브러리만 사용하는 URL 단축 웹 서버."""

import argparse
import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

from src.base62 import decode
from src.shortener import URLShortener


class ShortenerRequestHandler(BaseHTTPRequestHandler):
    """HTML 화면, JSON API, 코드 리다이렉트를 처리한다."""

    shortener = URLShortener()
    max_body_length = 16_384

    def do_GET(self) -> None:
        path = urlsplit(self.path).path
        if path == "/":
            self._send_html(200, _render_home())
        elif path == "/table":
            self._send_html(200, _render_table(self.shortener))
        elif path.startswith("/r/"):
            self._redirect(path.removeprefix("/r/"))
        else:
            self._send_json(404, {"error": "요청한 경로를 찾을 수 없습니다."})

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        if path == "/":
            self._shorten_form()
        elif path == "/shorten":
            self._shorten_json()
        else:
            self._send_json(404, {"error": "요청한 경로를 찾을 수 없습니다."})

    def _redirect(self, code: str) -> None:
        try:
            decode(code)
        except ValueError:
            self._send_json(400, {"error": "짧은 코드 형식이 올바르지 않습니다."})
            return

        try:
            url = self.shortener.expand(code)
        except KeyError:
            self._send_json(404, {"error": "등록되지 않은 짧은 코드입니다."})
            return

        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _shorten_json(self) -> None:
        try:
            body = self._read_body()
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self._send_json(400, {"error": f"잘못된 요청 본문입니다: {error}"})
            return

        if not isinstance(payload, dict) or not isinstance(payload.get("url"), str):
            self._send_json(400, {"error": "문자열 url 필드가 필요합니다."})
            return

        url = payload["url"]
        existing = self.shortener.lookup(url)
        try:
            code = self.shortener.shorten(url)
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return

        status = 200 if existing is not None else 201
        self._send_json(status, {"code": code, "short_url": f"/r/{code}"})

    def _shorten_form(self) -> None:
        try:
            body = self._read_body()
            form = parse_qs(
                body.decode("utf-8"),
                keep_blank_values=True,
                strict_parsing=True,
            )
        except (UnicodeDecodeError, ValueError) as error:
            self._send_html(
                400,
                _render_home(error=f"요청을 읽을 수 없습니다: {error}"),
            )
            return

        urls = form.get("url", [])
        if len(urls) != 1:
            self._send_html(400, _render_home(error="URL을 하나 입력해 주세요."))
            return

        url = urls[0]
        try:
            code = self.shortener.shorten(url)
        except ValueError as error:
            self._send_html(400, _render_home(url=url, error=str(error)))
            return

        self._send_html(200, _render_home(url=url, code=code))

    def _read_body(self) -> bytes:
        content_length = self.headers.get("Content-Length")
        try:
            length = int(content_length) if content_length is not None else -1
        except ValueError as error:
            raise ValueError("Content-Length가 올바르지 않습니다.") from error

        if length < 0 or length > self.max_body_length:
            raise ValueError("요청 본문 크기가 올바르지 않습니다.")

        body = self.rfile.read(length)
        if len(body) != length:
            raise ValueError("요청 본문이 끝나기 전에 연결이 종료되었습니다.")
        return body

    def _send_html(self, status: int, document: str) -> None:
        body = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, str]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _render_home(
    url: str = "", code: str | None = None, error: str | None = None
) -> str:
    escaped_url = html.escape(url, quote=True)
    message = ""
    if error is not None:
        message = f'<p class="error" role="alert">{html.escape(error)}</p>'
    elif code is not None:
        short_path = f"/r/{html.escape(code, quote=True)}"
        message = (
            '<section class="result"><p>단축 URL이 준비되었습니다.</p>'
            f'<p><a href="{short_path}">{short_path}</a></p></section>'
        )

    return (
        "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>URL 단축기</title>"
        "<style>body{font:16px sans-serif;max-width:760px;margin:3rem auto;"
        "padding:0 1rem;color:#222}input{box-sizing:border-box;width:100%;"
        "padding:.7rem;margin:.5rem 0}button{padding:.7rem 1.2rem}"
        ".error{color:#a20}.result{padding:1rem;background:#eef7ff}"
        "</style></head><body><h1>URL 단축기</h1>"
        '<form method="post" action="/">'
        '<label for="url">줄일 URL</label>'
        f'<input id="url" name="url" type="url" required value="{escaped_url}">'
        '<button type="submit">줄이기</button></form>'
        f"{message}<p><a href=\"/table\">해시 테이블 보기</a></p>"
        "</body></html>"
    )


def _render_table(shortener: URLShortener) -> str:
    if shortener.table_type == "linear_probing":
        return _render_linear_probing_table(shortener)
    return _render_chaining_table(shortener)


def _render_chaining_table(shortener: URLShortener) -> str:
    buckets = tuple(shortener.iter_url_buckets())
    rows: list[str] = []
    for bucket_index, bucket in enumerate(buckets):
        nodes: list[str] = []
        for node_index, (url, code) in enumerate(bucket):
            if node_index:
                nodes.append('<span class="arrow" aria-label="다음 노드">&rarr;</span>')

            trace = shortener.url_hash_trace(url)
            hash_value = trace[-1][2] if trace else 0
            hash_steps = "".join(
                "<li><code>"
                f"U+{ord(character):04X}: ({previous} × 31 + {ord(character)}) "
                f"mod 2<sup>32</sup> = {current}"
                "</code></li>"
                for character, previous, current in trace
            )
            calculation = (
                "<details><summary>호너 해시 계산 과정</summary>"
                f"<p>최종 해시 {hash_value}, 버킷 "
                f"{hash_value} mod {len(buckets)} = {bucket_index}</p>"
                f"<ol>{hash_steps}</ol></details>"
            )
            short_path = f"/r/{html.escape(code, quote=True)}"
            nodes.append(
                '<article class="node"><dl>'
                f"<dt>URL 키</dt><dd><code>{html.escape(url)}</code></dd>"
                f"<dt>짧은 코드</dt><dd><code>{html.escape(code)}</code></dd>"
                f"<dt>짧은 링크</dt><dd><a href=\"{short_path}\">"
                f"{short_path}</a></dd></dl>{calculation}</article>"
            )

        chain = (
            '<div class="chain">'
            + "".join(nodes)
            + '<span class="arrow" aria-label="마지막 노드">→ NULL</span></div>'
            if nodes
            else '<span class="empty">NULL</span>'
        )
        rows.append(
            f"<tr><th scope=\"row\">{bucket_index}</th><td>"
            f'<p class="chain-length">체인 길이: {len(bucket)}</p>{chain}</td></tr>'
        )

    return (
        "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>현재 해시 테이블</title>"
        "<style>body{font:15px sans-serif;margin:2rem;color:#222}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;"
        "padding:.7rem;text-align:left;vertical-align:top}th{width:3rem}"
        ".chain{display:flex;align-items:stretch;gap:.6rem;overflow-x:auto}"
        ".node{min-width:18rem;max-width:32rem;padding:.7rem;border:1px solid #789;"
        "border-radius:.4rem;background:#f8fbff}.arrow{align-self:center;font-size:2rem}"
        "dl{display:grid;grid-template-columns:6rem minmax(0,1fr);gap:.4rem}"
        "dd{margin:0;overflow-wrap:anywhere}code{white-space:pre-wrap}"
        "details{margin-top:.7rem}li{margin:.25rem 0}.empty{color:#777}"
        "</style></head><body><h1>현재 URL → 코드 해시 테이블</h1>"
        f"<p>버킷 수: {len(buckets)} · URL 수: {sum(map(len, buckets))}</p>"
        '<p><a href="/">URL 단축기로 돌아가기</a></p>'
        "<table><thead><tr><th>버킷</th><th>연결 리스트 (노드 → 다음 노드)</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table>"
        "</body></html>"
    )


def _render_linear_probing_table(shortener: URLShortener) -> str:
    slots = tuple(shortener.iter_url_buckets())
    rows: list[str] = []
    for slot_index, slot in enumerate(slots):
        if not slot:
            content = '<span class="empty">비어 있음</span>'
        else:
            url, code = slot[0]
            trace = shortener.url_hash_trace(url)
            hash_value = trace[-1][2] if trace else 0
            start_index = hash_value % len(slots)
            probe_count = shortener.url_lookup_cost(url)
            hash_steps = "".join(
                "<li><code>"
                f"U+{ord(character):04X}: ({previous} × 31 + {ord(character)}) "
                f"mod 2<sup>32</sup> = {current}"
                "</code></li>"
                for character, previous, current in trace
            )
            short_path = f"/r/{html.escape(code, quote=True)}"
            content = (
                '<article class="slot-entry"><dl>'
                f"<dt>URL 키</dt><dd><code>{html.escape(url)}</code></dd>"
                f"<dt>짧은 코드</dt><dd><code>{html.escape(code)}</code></dd>"
                f"<dt>짧은 링크</dt><dd><a href=\"{short_path}\">"
                f"{short_path}</a></dd>"
                f"<dt>시작 칸</dt><dd>{start_index}</dd>"
                f"<dt>들여다본 칸 수</dt><dd>{probe_count}</dd>"
                "</dl><details><summary>호너 해시 계산 과정</summary>"
                f"<p>최종 해시 {hash_value}, 시작 칸 "
                f"{hash_value} mod {len(slots)} = {start_index}, "
                f"현재 저장 칸 {slot_index}</p>"
                f"<ol>{hash_steps}</ol></details></article>"
            )

        rows.append(
            f"<tr><th scope=\"row\">{slot_index}</th><td>{content}</td></tr>"
        )

    return (
        "<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>선형 탐지 해시 테이블</title>"
        "<style>body{font:15px sans-serif;margin:2rem;color:#222}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;"
        "padding:.7rem;text-align:left;vertical-align:top}th{width:3rem}"
        ".slot-entry{padding:.7rem;border:1px solid #789;border-radius:.4rem;"
        "background:#f8fbff}.empty{color:#777}dl{display:grid;"
        "grid-template-columns:8rem minmax(0,1fr);gap:.4rem}"
        "dd{margin:0;overflow-wrap:anywhere}code{white-space:pre-wrap}"
        "details{margin-top:.7rem}li{margin:.25rem 0}"
        "</style></head><body><h1>선형 탐지 URL → 코드 테이블</h1>"
        f"<p>슬롯 수: {len(slots)} · URL 수: {sum(map(len, slots))}</p>"
        '<p><a href="/">URL 단축기로 돌아가기</a></p>'
        "<table><thead><tr><th>칸 번호</th><th>상태 및 항목</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></body></html>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="URL 단축 웹 서버")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--table",
        choices=("chaining", "linear_probing"),
        default="chaining",
    )
    arguments = parser.parse_args()

    ShortenerRequestHandler.shortener = URLShortener(table_type=arguments.table)
    with HTTPServer((arguments.host, arguments.port), ShortenerRequestHandler) as server:
        print(
            f"URL 단축 서버 실행 중: http://{arguments.host}:{arguments.port} "
            f"(table={arguments.table})"
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
