import unittest

from amr_diagnostics.status import ERROR, OK, STALE, WARN
from amr_diagnostics.status import age_level, aggregate_level, upper_threshold_level


class DiagnosticStatusTests(unittest.TestCase):
    def test_age_levels_include_stale_when_no_sample(self):
        self.assertEqual(age_level(None, 0.5, 2.0), STALE)
        self.assertEqual(age_level(0.2, 0.5, 2.0), OK)
        self.assertEqual(age_level(1.0, 0.5, 2.0), WARN)
        self.assertEqual(age_level(2.1, 0.5, 2.0), STALE)

    def test_threshold_levels(self):
        self.assertEqual(upper_threshold_level(50.0, 80.0, 95.0), OK)
        self.assertEqual(upper_threshold_level(80.0, 80.0, 95.0), WARN)
        self.assertEqual(upper_threshold_level(95.0, 80.0, 95.0), ERROR)

    def test_aggregate_priority(self):
        self.assertEqual(aggregate_level([OK, WARN]), WARN)
        self.assertEqual(aggregate_level([STALE, ERROR]), ERROR)


if __name__ == "__main__":
    unittest.main()
