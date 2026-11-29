import unittest

from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


class LinearProbingTableTests(unittest.TestCase):
    def test_collision_wraps_from_last_slot_to_zero(self):
        table = LinearProbingTable(bucket_count=8, max_load=None)
        table.insert("g", "last-slot")
        table.insert("o", "wrapped-slot")

        self.assertEqual(len(table), 2)
        self.assertEqual(table.bucket_count, 8)
        self.assertEqual(table.get("g"), "last-slot")
        self.assertEqual(table.get("o"), "wrapped-slot")
        self.assertTrue(table.contains("g"))
        self.assertTrue(table.contains("o"))
        self.assertEqual(table.get_with_comparisons("g"), ("last-slot", 1))
        self.assertEqual(table.get_with_comparisons("o"), ("wrapped-slot", 2))
        self.assertEqual(tuple(table.iter_buckets())[7], (("g", "last-slot"),))
        self.assertEqual(tuple(table.iter_buckets())[0], (("o", "wrapped-slot"),))

    def test_existing_key_update_and_horner_trace(self):
        table = LinearProbingTable(bucket_count=8, max_load=None)
        table.insert("ab", "first")
        table.insert("ab", "updated")

        self.assertEqual(len(table), 1)
        self.assertEqual(table.get("ab"), "updated")
        self.assertEqual(
            table.hash_trace("ab"),
            (("a", 0, 97), ("b", 97, 3105)),
        )
        self.assertEqual(table.hash_trace("ab"), HashTable().hash_trace("ab"))
        self.assertEqual(len(tuple(table.iter_buckets())), 8)

    def test_growth_preserves_entries_after_load_limit(self):
        table = LinearProbingTable()
        for index in range(6):
            table.insert(f"key-{index}", index)

        self.assertEqual(table.bucket_count, 8)
        table.insert("key-6", 6)

        self.assertEqual(table.bucket_count, 16)
        self.assertEqual(len(table), 7)
        for index in range(7):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), index)

    def test_failed_search_stops_at_empty_slot_and_counts_it(self):
        table = LinearProbingTable(bucket_count=8, max_load=None)
        table.insert("g", 1)  # 7번 칸
        table.insert("o", 2)  # 7번이 차 있어 0번 칸

        # "a"(97)는 1번 칸에서 시작, 바로 빈칸 → 1칸
        self.assertEqual(table.get_with_comparisons("a"), (None, 1))
        # "w"(119)는 7번에서 시작 → 7(g), 0(o), 1(빈칸) → 3칸
        self.assertEqual(table.get_with_comparisons("w"), (None, 3))

    def test_full_fixed_table_terminates_and_rejects_new_key(self):
        table = LinearProbingTable(bucket_count=3, max_load=None)
        for key in ("first", "second", "third"):
            table.insert(key, key)

        self.assertEqual(table.get_with_comparisons("missing"), (None, 3))
        self.assertFalse(table.contains("missing"))
        with self.assertRaises(OverflowError):
            table.insert("fourth", "fourth")

        table.insert("second", "updated")
        self.assertEqual(table.get("second"), "updated")
        self.assertEqual(len(table), 3)

    def test_bucket_and_key_validation_matches_hash_table(self):
        with self.assertRaises(ValueError):
            LinearProbingTable(bucket_count=0)

        table = LinearProbingTable()
        with self.assertRaises(TypeError):
            table.insert(1, "value")
        with self.assertRaises(TypeError):
            table.get(1)


if __name__ == "__main__":
    unittest.main()
