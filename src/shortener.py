"""메모리 기반 URL 단축기."""

from collections.abc import Iterator
from typing import Literal
from urllib.parse import urlsplit

from src.base62 import encode
from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


class URLShortener:
    """URL과 base62 코드의 양방향 매핑을 관리한다."""

    def __init__(
        self, table_type: Literal["chaining", "linear_probing"] = "chaining"
    ) -> None:
        self._table_type = table_type
        if table_type == "chaining":
            self._url_to_code: HashTable[str] | LinearProbingTable[str] = (
                HashTable()
            )
            self._code_to_url: HashTable[str] | LinearProbingTable[str] = (
                HashTable()
            )
        elif table_type == "linear_probing":
            self._url_to_code = LinearProbingTable()
            self._code_to_url = LinearProbingTable()
        else:
            raise ValueError(f"지원하지 않는 해시 테이블 방식입니다: {table_type!r}")
        self._next_id = 0

    @property
    def table_type(self) -> Literal["chaining", "linear_probing"]:
        return self._table_type

    def lookup(self, url: str) -> str | None:
        """이미 등록된 URL의 코드를 반환하고, 없으면 None을 반환한다."""
        return self._url_to_code.get(url)

    def url_lookup_cost(self, url: str) -> int:
        """URL 검색 중 비교한 노드 또는 조사한 슬롯 수를 반환한다."""
        _, count = self._url_to_code.get_with_comparisons(url)
        return count

    def iter_url_buckets(self) -> Iterator[tuple[tuple[str, str], ...]]:
        """URL-코드 테이블의 버킷 및 체인 순서를 스냅샷으로 제공한다."""
        return self._url_to_code.iter_buckets()

    def url_hash_trace(self, url: str) -> tuple[tuple[str, int, int], ...]:
        """URL 키의 호너 해시 계산 과정을 반환한다."""
        return self._url_to_code.hash_trace(url)

    def shorten(self, url: str) -> str:
        """유효한 절대 HTTP(S) URL에 코드를 발급하거나 기존 코드를 돌려준다."""
        self._validate_url(url)

        existing_code = self._url_to_code.get(url)
        if existing_code is not None:
            return existing_code

        code = encode(self._next_id)
        self._next_id += 1
        self._url_to_code.insert(url, code)
        self._code_to_url.insert(code, url)
        return code

    def expand(self, code: str) -> str:
        """등록된 코드를 원래 URL로 바꾸고, 미등록 코드는 KeyError로 알린다."""
        url = self._code_to_url.get(code)
        if url is None:
            raise KeyError(code)
        return url

    @staticmethod
    def _validate_url(url: str) -> None:
        if not isinstance(url, str):
            raise TypeError("URL은 문자열이어야 합니다.")
        if len(url) > 2048:
            raise ValueError("URL은 2048자를 넘을 수 없습니다.")
        if any(character.isspace() for character in url):
            raise ValueError("URL에 공백을 포함할 수 없습니다.")

        try:
            parsed = urlsplit(url)
            hostname = parsed.hostname
        except ValueError as error:
            raise ValueError("유효하지 않은 URL입니다.") from error

        if parsed.scheme not in ("http", "https") or not hostname:
            raise ValueError("URL은 http 또는 https 스킴과 호스트가 필요합니다.")
