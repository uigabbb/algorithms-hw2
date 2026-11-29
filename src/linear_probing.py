"""문자열 키를 위한 선형 탐지 해시 테이블."""

from collections.abc import Iterator
from typing import Generic, TypeVar


V = TypeVar("V")


class LinearProbingTable(Generic[V]):
    """호너 해시와 선형 탐지를 사용하는 개방 주소 해시 테이블."""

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

        self._slots: list[tuple[str, V] | None] = [None] * bucket_count
        self._size = 0
        self._max_load = max_load

    @property
    def bucket_count(self) -> int:
        return len(self._slots)

    def __len__(self) -> int:
        return self._size

    def iter_buckets(self) -> Iterator[tuple[tuple[str, V], ...]]:
        """슬롯 순서를 보존한 읽기 전용 스냅샷을 반환한다."""
        for entry in self._slots:
            yield () if entry is None else (entry,)

    def hash_trace(self, key: str) -> tuple[tuple[str, int, int], ...]:
        """각 문자에 대해 (문자, 이전 해시, 갱신된 해시)를 반환한다."""
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        hash_value = 0
        trace: list[tuple[str, int, int]] = []
        for character in key:
            next_hash_value = (
                hash_value * self._HASH_BASE + ord(character)
            ) % self._HASH_MODULUS
            trace.append((character, hash_value, next_hash_value))
            hash_value = next_hash_value
        return tuple(trace)

    def insert(self, key: str, value: V) -> None:
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        while True:
            start_index = self._bucket_index(key)
            for offset in range(self.bucket_count):
                index = (start_index + offset) % self.bucket_count
                entry = self._slots[index]
                if entry is None:
                    self._slots[index] = (key, value)
                    self._size += 1
                    while (
                        self._max_load is not None
                        and self._size / self.bucket_count > self._max_load
                    ):
                        self._resize()
                    return

                if entry[0] == key:
                    self._slots[index] = (key, value)
                    return

            if self._max_load is None:
                raise OverflowError("해시 테이블에 빈 슬롯이 없습니다.")
            self._resize()

    def get(self, key: str) -> V | None:
        value, _ = self.get_with_comparisons(key)
        return value

    def get_with_comparisons(self, key: str) -> tuple[V | None, int]:
        """키의 값과 검색 중 살펴본 슬롯 수를 반환한다."""
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        start_index = self._bucket_index(key)
        for offset in range(self.bucket_count):
            index = (start_index + offset) % self.bucket_count
            entry = self._slots[index]
            if entry is None:
                return None, offset + 1
            if entry[0] == key:
                return entry[1], offset + 1
        return None, self.bucket_count

    def contains(self, key: str) -> bool:
        if not isinstance(key, str):
            raise TypeError("키는 문자열이어야 합니다.")

        start_index = self._bucket_index(key)
        for offset in range(self.bucket_count):
            entry = self._slots[(start_index + offset) % self.bucket_count]
            if entry is None:
                return False
            if entry[0] == key:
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
        old_slots = self._slots
        self._slots = [None] * (len(old_slots) * 2)
        self._size = 0

        for entry in old_slots:
            if entry is not None:
                self._insert_without_resize(*entry)

    def _insert_without_resize(self, key: str, value: V) -> None:
        start_index = self._bucket_index(key)
        for offset in range(self.bucket_count):
            index = (start_index + offset) % self.bucket_count
            if self._slots[index] is None:
                self._slots[index] = (key, value)
                self._size += 1
                return

        raise RuntimeError("확장된 해시 테이블에 빈 슬롯이 없습니다.")
