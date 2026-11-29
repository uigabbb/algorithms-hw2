"""문자열 키를 위한 개별 체이닝 해시 테이블."""

from typing import Generic, TypeVar


V = TypeVar("V")


class HashTable(Generic[V]):
    """고정 규칙의 호너 해시와 개별 체이닝을 사용하는 해시 테이블."""

    _INITIAL_BUCKET_COUNT = 8
    _LOAD_FACTOR_LIMIT = 0.75
    _HASH_MODULUS = 2**32
    _HASH_BASE = 31

    def __init__(self) -> None:
        self._buckets: list[list[tuple[str, V]]] = [
            [] for _ in range(self._INITIAL_BUCKET_COUNT)
        ]
        self._size = 0

    @property
    def bucket_count(self) -> int:
        return len(self._buckets)

    def __len__(self) -> int:
        return self._size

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
        if self._size / self.bucket_count > self._LOAD_FACTOR_LIMIT:
            self._resize()

    def get(self, key: str) -> V | None:
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        bucket = self._buckets[self._bucket_index(key)]
        for stored_key, value in bucket:
            if stored_key == key:
                return value
        return None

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
            hash_value = (
                hash_value * self._HASH_BASE + ord(character)
            ) % self._HASH_MODULUS
        return hash_value % self.bucket_count

    def _resize(self) -> None:
        old_buckets = self._buckets
        self._buckets = [[] for _ in range(len(old_buckets) * 2)]

        for bucket in old_buckets:
            for key, value in bucket:
                self._buckets[self._bucket_index(key)].append((key, value))
