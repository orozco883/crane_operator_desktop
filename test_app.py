import csv
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app import (
    CraneOperatorApp,
    capacity_for_radius,
    capacity_step_points,
    evaluate_capacity,
    format_time,
    game_distance,
    write_lift_history_csv,
)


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

    def test_graph_step_curve_matches_capacity_at_each_step_boundary(self):
        radii, capacities = capacity_step_points()

        self.assertEqual(len(radii), len(capacities))
        self.assertEqual(
            list(zip(radii, capacities)),
            [
                (50.0, 20_000),
                (math.nextafter(50.0, math.inf), 13_000),
                (75.0, 13_000),
                (math.nextafter(75.0, math.inf), 9_000),
                (100.0, 9_000),
                (math.nextafter(100.0, math.inf), 7_000),
                (125.0, 7_000),
                (math.nextafter(125.0, math.inf), 5_500),
                (150.0, 5_500),
            ],
        )
        for radius, capacity in zip(radii, capacities):
            self.assertEqual(capacity_for_radius(radius), capacity)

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


class CsvExportTests(unittest.TestCase):
    def setUp(self):
        self.app = CraneOperatorApp.__new__(CraneOperatorApp)
        self.app.root = object()
        self.app.set_status = Mock()
        self.app.lift_history = [(12_000, 74, 92.3076923077, "Successful")]

    def test_csv_file_has_excel_friendly_headers_and_lift_values(self):
        entries = [
            (12_000, 74, 92.3076923077, "Successful"),
            (8_000, 100, 88.8888888889, "Failed"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lift-history.csv"
            write_lift_history_csv(str(path), entries)
            with path.open(newline="", encoding="utf-8-sig") as csv_file:
                rows = list(csv.reader(csv_file))

        self.assertEqual(
            rows[0],
            ["Load Weight (lb)", "Operating Radius (ft)",
             "Capacity Percentage (%)", "Lift Outcome"],
        )
        self.assertEqual(rows[1], ["12000", "74", "92.31", "Successful"])
        self.assertEqual(rows[2], ["8000", "100", "88.89", "Failed"])

    def test_export_uses_selected_save_path_and_reports_success(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            with patch("app.filedialog.asksaveasfilename", return_value=str(path)):
                self.app.export_history()
            self.assertTrue(path.is_file())

        self.app.set_status.assert_called_once_with(
            "Exported 1 lift record(s) to CSV.", "success"
        )

    def test_empty_history_reports_status_without_opening_dialog(self):
        self.app.lift_history = []
        with patch("app.filedialog.asksaveasfilename") as save_dialog:
            self.app.export_history()

        save_dialog.assert_not_called()
        self.app.set_status.assert_called_once_with(
            "There is no lift history to export.", "warning"
        )

    def test_cancelled_save_reports_status_without_writing(self):
        with patch("app.filedialog.asksaveasfilename", return_value=""):
            with patch("app.write_lift_history_csv") as write_csv:
                self.app.export_history()

        write_csv.assert_not_called()
        self.app.set_status.assert_called_once_with("CSV export canceled.")

    def test_write_error_is_reported(self):
        with patch("app.filedialog.asksaveasfilename", return_value="history.csv"):
            with patch("app.write_lift_history_csv", side_effect=OSError("disk full")):
                with patch("app.messagebox.showerror") as show_error:
                    self.app.export_history()

        show_error.assert_called_once()
        self.assertIn("disk full", show_error.call_args.args[1])
        self.app.set_status.assert_called_once_with(
            "CSV export failed. Check the file location and permissions.", "error"
        )


if __name__ == "__main__":
    unittest.main()
