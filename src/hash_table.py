"""문자열 키를 위한 개별 체이닝 해시 테이블."""

from collections.abc import Iterator
from typing import Generic, TypeVar


V = TypeVar("V")


class HashTable(Generic[V]):
    """고정 규칙의 호너 해시와 개별 체이닝을 사용하는 해시 테이블."""

    _INITIAL_BUCKET_COUNT = 8
    _LOAD_FACTOR_LIMIT = 0.75
    _HASH_MODULUS = 2**32
    _HASH_BASE = 31

    def __init__(
        self,
        bucket_count: int = _INITIAL_BUCKET_COUNT,
        max_load: float | None = _LOAD_FACTOR_LIMIT,
    ) -> None:
        if not isinstance(bucket_count, int) or isinstance(bucket_count, bool):
            raise TypeError("버킷 수는 정수여야 합니다.")
        if bucket_count < 1:
            raise ValueError("버킷 수는 1 이상이어야 합니다.")
        if max_load is not None:
            if not isinstance(max_load, (int, float)) or isinstance(max_load, bool):
                raise TypeError("최대 적재율은 숫자 또는 None이어야 합니다.")
            if max_load <= 0:
                raise ValueError("최대 적재율은 0보다 커야 합니다.")

        self._buckets: list[list[tuple[str, V]]] = [
            [] for _ in range(bucket_count)
        ]
        self._size = 0
        self._max_load = max_load

    @property
    def bucket_count(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

    def iter_buckets(self) -> Iterator[tuple[tuple[str, V], ...]]:
        """버킷 순서와 체인 순서를 보존한 읽기 전용 스냅샷을 반환한다."""
        for bucket in self._buckets:
            yield tuple(bucket)

    def hash_trace(self, key: str) -> tuple[tuple[str, int, int], ...]:
        """각 문자에 대해 (문자, 이전 해시, 갱신된 해시)를 반환한다."""
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        hash_value = 0
        trace: list[tuple[str, int, int]] = []
        for character in key:
            next_hash_value = self._next_hash_value(hash_value, character)
            trace.append((character, hash_value, next_hash_value))
            hash_value = next_hash_value
        return tuple(trace)

    def insert(self, key: str, value: V) -> None:
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        bucket = self._buckets[self._bucket_index(key)]
        for index, (stored_key, _) in enumerate(bucket):
            if stored_key == key:
                bucket[index] = (key, value)
                return

        bucket.append((key, value))
        self._size += 1
        while (
            self._max_load is not None
            and self._size / self.bucket_count > self._max_load
        ):
            self._resize()

    def get(self, key: str) -> V | None:
        value, _ = self.get_with_comparisons(key)
        return value

    def get_with_comparisons(self, key: str) -> tuple[V | None, int]:
        """키의 값과 검색 중 비교한 체인 노드 수를 반환한다."""
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        bucket = self._buckets[self._bucket_index(key)]
        comparisons = 0
        for stored_key, value in bucket:
            comparisons += 1
            if stored_key == key:
                return value, comparisons
        return None, comparisons

    def contains(self, key: str) -> bool:
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        bucket = self._buckets[self._bucket_index(key)]
        for stored_key, _ in bucket:
            if stored_key == key:
                return True
        return False

    def _bucket_index(self, key: str) -> int:
        hash_value = 0
        for character in key:
            hash_value = self._next_hash_value(hash_value, character)
        return hash_value % self.bucket_count

    def _next_hash_value(self, hash_value: int, character: str) -> int:
        return (
            hash_value * self._HASH_BASE + ord(character)
        ) % self._HASH_MODULUS

    def _resize(self) -> None:
        old_buckets = self._buckets
        self._buckets = [[] for _ in range(len(old_buckets) * 2)]

        for bucket in old_buckets:
            for key, value in bucket:
                self._buckets[self._bucket_index(key)].append((key, value))
