import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_colliding_keys_remain_independently_searchable(self):
        table = HashTable()

        # "a" and "i" map to the same bucket with the specified hash.
        table.insert("a", "first")
        table.insert("i", "second")

        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.get("i"), "second")
        self.assertEqual(len(table), 2)

    def test_grows_only_after_load_factor_exceeds_threshold(self):
        table = HashTable()

        self.assertEqual(table.bucket_count, 8)
        for index in range(6):
            table.insert(f"key-{index}", f"value-{index}")

        self.assertEqual(len(table), 6)
        self.assertEqual(table.bucket_count, 8)

        table.insert("key-6", "value-6")

        self.assertEqual(len(table), 7)
        self.assertEqual(table.bucket_count, 16)
        for index in range(7):
            with self.subTest(index=index):
                self.assertEqual(table.get(f"key-{index}"), f"value-{index}")

    def test_fixed_capacity_disables_growth_and_counts_compared_nodes(self):
        table = HashTable(bucket_count=1, max_load=None)
        table.insert("first", 1)
        table.insert("second", 2)

        self.assertEqual(table.bucket_count, 1)
        self.assertEqual(table.get_with_comparisons("second"), (2, 2))
        self.assertEqual(table.get_with_comparisons("missing"), (None, 2))

    def test_bucket_snapshot_and_horner_trace(self):
        table = HashTable(bucket_count=8)
        table.insert("a", "first")
        table.insert("i", "second")

        self.assertEqual(
            table.hash_trace("ab"),
            (("a", 0, 97), ("b", 97, 3105)),
        )
        self.assertEqual(
            tuple(table.iter_buckets())[1],
            (("a", "first"), ("i", "second")),
        )


if __name__ == "__main__":
    unittest.main()
