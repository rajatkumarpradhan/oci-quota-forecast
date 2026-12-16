import unittest

from quota_forecast import forecast as qf

CSV = "date,used_units\n" + "\n".join(
    "2026-12-0%d,%d" % (index + 1, 100 + index * 10) for index in range(9)
) + "\n"


class TestParse(unittest.TestCase):
    def test_parses_rows(self):
        points = qf.parse_series("date,used_units\n2026-12-01,10\n2026-12-02,20\n")
        self.assertEqual(points, [(0, 10.0), (1, 20.0)])

    def test_skips_blank_values(self):
        points = qf.parse_series("date,used_units\n2026-12-01,10\n2026-12-02,\n")
        self.assertEqual(points, [(0, 10.0)])

    def test_missing_column(self):
        with self.assertRaises(ValueError):
            qf.parse_series("date,other\n2026-12-01,10\n")

    def test_no_header(self):
        with self.assertRaises(ValueError):
            qf.parse_series("")

    def test_non_numeric(self):
        with self.assertRaises(ValueError):
            qf.parse_series("date,used_units\n2026-12-01,ten\n")

    def test_no_rows(self):
        with self.assertRaises(ValueError):
            qf.parse_series("date,used_units\n")


class TestSlope(unittest.TestCase):
    def test_flat(self):
        self.assertEqual(qf.slope([(0, 5.0), (1, 5.0), (2, 5.0)]), 0.0)

    def test_rising(self):
        self.assertAlmostEqual(qf.slope([(0, 0.0), (1, 10.0), (2, 20.0)]), 10.0)

    def test_falling(self):
        self.assertAlmostEqual(qf.slope([(0, 20.0), (1, 10.0), (2, 0.0)]), -10.0)

    def test_single_point_has_no_slope(self):
        self.assertEqual(qf.slope([(0, 7.0)]), 0.0)

    def test_recent_slope_uses_the_tail(self):
        points = [(0, 0.0), (1, 100.0), (2, 200.0), (3, 210.0), (4, 220.0), (5, 230.0)]
        self.assertLess(qf.recent_slope(points, window=3), qf.slope(points))

    def test_recent_slope_short_series(self):
        self.assertAlmostEqual(qf.recent_slope([(0, 0.0), (1, 5.0)]), 5.0)


class TestDays(unittest.TestCase):
    def test_never(self):
        self.assertIsNone(qf.days_to_limit(10.0, 0.0, 100.0))

    def test_declining_never(self):
        self.assertIsNone(qf.days_to_limit(10.0, -5.0, 100.0))

    def test_already_over(self):
        self.assertEqual(qf.days_to_limit(150.0, 5.0, 100.0), 0.0)

    def test_simple(self):
        self.assertAlmostEqual(qf.days_to_limit(50.0, 10.0, 100.0), 5.0)


class TestSeverity(unittest.TestCase):
    def test_over_limit_is_critical(self):
        result = qf.analyze(CSV, 150)
        self.assertEqual(result["severity"], "critical")
        self.assertTrue(result["needs_quota_request"])

    def test_zero_limit_is_critical(self):
        self.assertEqual(qf.analyze(CSV, 0)["severity"], "critical")

    def test_short_history_is_medium(self):
        result = qf.analyze("date,used_units\n2026-12-01,10\n2026-12-02,20\n", 1000)
        self.assertEqual(result["severity"], "medium")

    def test_flat_series_needs_nothing(self):
        flat = "date,used_units\n" + "\n".join("2026-12-0%d,50" % (i + 1) for i in range(6)) + "\n"
        result = qf.analyze(flat, 1000)
        self.assertEqual(result["severity"], "none")
        self.assertFalse(result["needs_quota_request"])

    def test_declining_series_needs_nothing(self):
        declining = "date,used_units\n" + "\n".join("2026-12-0%d,%d" % (i + 1, 500 - i * 20) for i in range(6)) + "\n"
        self.assertEqual(qf.analyze(declining, 1000)["severity"], "none")

    def test_distant_limit_is_low(self):
        result = qf.analyze(CSV, 100000)
        self.assertEqual(result["severity"], "low")

    def test_near_limit_is_high(self):
        result = qf.analyze(CSV, 250)
        self.assertEqual(result["severity"], "high")


class TestAnalyze(unittest.TestCase):
    def test_bad_limit(self):
        self.assertEqual(qf.analyze(CSV, "2000")["error"], "limit must be a number")

    def test_bad_csv(self):
        result = qf.analyze("date,used_units\n2026-12-01,abc\n", 100)
        self.assertIn("not a number", result["error"])

    def test_forecast_shape(self):
        result = qf.analyze(CSV, 2000)
        self.assertTrue(result["ok"])
        data = result["forecast"]
        self.assertEqual(data["points"], 9)
        self.assertAlmostEqual(data["slope_per_day"], 10.0)
        self.assertIsNotNone(data["days_to_limit"])

    def test_sample_file(self):
        with open("samples/usage.csv", encoding="utf-8") as handle:
            text = handle.read()
        result = qf.analyze(text, 2000)
        self.assertTrue(result["ok"])
        self.assertEqual(result["severity"], "high")
        self.assertEqual(result["forecast"]["points"], 14)

    def test_sample_file_plenty_of_room(self):
        with open("samples/usage.csv", encoding="utf-8") as handle:
            text = handle.read()
        self.assertEqual(qf.analyze(text, 100000)["severity"], "low")


if __name__ == "__main__":
    unittest.main()
