import unittest

import reachcheck as rc


class TestReachcheck(unittest.TestCase):
    def test_wilson_known_value(self):
        lo, hi = rc.wilson(50, 100)
        self.assertAlmostEqual(lo, 0.4038, places=3)
        self.assertAlmostEqual(hi, 0.5962, places=3)
        self.assertEqual(rc.wilson(0, 0), (0.0, 0.0))

    def test_p_value_symmetry_and_range(self):
        p = rc.two_proportion_p(30, 100, 60, 100)
        self.assertLess(p, 0.001)
        self.assertAlmostEqual(p, rc.two_proportion_p(60, 100, 30, 100))
        self.assertAlmostEqual(rc.two_proportion_p(50, 100, 50, 100), 1.0)

    def test_flags_under_reached_group(self):
        rep = rc.analyse([("A", 1000, 600), ("B", 1000, 610), ("C", 500, 150)])
        status = {g["group"]: g["status"] for g in rep["groups"]}
        self.assertEqual(status, {"A": "ok", "B": "ok", "C": "under-reached"})
        c = rep["groups"][2]
        self.assertAlmostEqual(c["ratio"], 0.30 / 0.605, places=3)
        self.assertEqual(c["gap_people"], round(0.605 * 500 - 150))

    def test_small_groups_are_suppressed(self):
        rep = rc.analyse([("A", 1000, 600), ("tiny", 6, 0)])
        tiny = rep["groups"][1]
        self.assertEqual(tiny["status"], "too few to report")
        self.assertIsNone(tiny["served"])
        self.assertNotIn(" 6 ", rc.format_text(rep))

    def test_lower_but_not_clear(self):
        rep = rc.analyse([("A", 1000, 600), ("B", 20, 9)])
        self.assertEqual(rep["groups"][1]["status"], "lower, not clear")

    def test_overall(self):
        rep = rc.analyse([("A", 100, 50), ("B", 100, 30)])
        self.assertEqual(rep["overall"], {"eligible": 200, "served": 80, "reach": 0.4})


if __name__ == "__main__":
    unittest.main()
