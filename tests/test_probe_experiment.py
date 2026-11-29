import unittest

from experiments.probe_experiment import _load_factors


class ProbeExperimentTests(unittest.TestCase):
    def test_load_factors_include_both_endpoints(self):
        self.assertEqual(
            _load_factors(),
            [step * 0.25 for step in range(1, 17)],
        )


if __name__ == "__main__":
    unittest.main()
