import unittest

from app import capacity_for_radius, evaluate_capacity, format_time, game_distance


class CapacityRulesTests(unittest.TestCase):
    def test_required_validation_cases(self):
        cases = (
            (11_700, 74, 13_000, 90.0, True, False),
            (13_000, 75, 13_000, 100.0, True, False),
            (10_000, 76, 9_000, 111.1111111111, True, True),
        )
        for weight, radius, capacity, percentage, warning, tip_over in cases:
            with self.subTest(weight=weight, radius=radius):
                result = evaluate_capacity(weight, radius)
                self.assertEqual(result.capacity, capacity)
                self.assertAlmostEqual(result.percentage, percentage, places=8)
                self.assertEqual(result.warning, warning)
                self.assertEqual(result.tip_over, tip_over)

    def test_doubling_load_doubles_capacity_percentage(self):
        light = evaluate_capacity(2_000, 100)
        heavy = evaluate_capacity(4_000, 100)
        self.assertAlmostEqual(light.percentage, 22.2222222222, places=8)
        self.assertAlmostEqual(heavy.percentage, 44.4444444444, places=8)
        self.assertAlmostEqual(heavy.percentage, light.percentage * 2, places=10)
        self.assertFalse(light.warning)
        self.assertFalse(heavy.warning)

    def test_web_regression_case_warns_at_exactly_ninety_percent(self):
        result = evaluate_capacity(8_100, 100)
        self.assertEqual(result.capacity, 9_000)
        self.assertEqual(result.percentage, 90)
        self.assertTrue(result.warning)
        self.assertFalse(result.tip_over)

    def test_radius_uses_next_chart_point_and_clamps(self):
        self.assertEqual(capacity_for_radius(50), 20_000)
        self.assertEqual(capacity_for_radius(74), 13_000)
        self.assertEqual(capacity_for_radius(76), 9_000)
        self.assertEqual(capacity_for_radius(151), 5_500)

    def test_exact_capacity_warns_without_tipping(self):
        result = evaluate_capacity(13_000, 75)
        self.assertTrue(result.warning)
        self.assertFalse(result.tip_over)


class GameplayHelpersTests(unittest.TestCase):
    def test_ground_distance_and_height_are_included(self):
        self.assertEqual(game_distance(56, 0, 56), 0)
        self.assertEqual(game_distance(60, 0, 56), 4)
        self.assertEqual(game_distance(56, 3, 56), 3)

    def test_timer_format(self):
        self.assertEqual(format_time(120), "02:00")
        self.assertEqual(format_time(9), "00:09")


if __name__ == "__main__":
    unittest.main()
