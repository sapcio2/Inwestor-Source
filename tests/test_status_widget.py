"""Testy StatusWidget dla Inwestora 4.0."""

import tkinter as tk
import unittest

from app.dashboard.widgets.status_widget import StatusWidget
from app.intelligence.priority_engine import PriorityEngine
from app.intelligence.status_item import DashboardStatus, StatusItem


class StatusWidgetTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Brak dostępnego środowiska graficznego: {exc}")

    def tearDown(self):
        if hasattr(self, "root"):
            self.root.destroy()

    def test_widget_displays_default_status(self):
        widget = StatusWidget(
            self.root,
            priority_engine=PriorityEngine(),
        )

        self.assertEqual(
            widget.status_var.get(),
            "✓ Wszystko w porządku",
        )
        self.assertEqual(
            widget.message_var.get(),
            "Brak zdarzeń wymagających uwagi.",
        )

    def test_widget_displays_up_to_three_status_item_titles(self):
        widget = StatusWidget(
            self.root,
            priority_engine=PriorityEngine(),
        )

        result = DashboardStatus(
            status="WARNING",
            message="Cztery sprawy wymagają uwagi.",
            items=(
                StatusItem(
                    level="WARNING",
                    title="Pierwszy alert",
                    message="Pierwszy komunikat.",
                    priority=90,
                ),
                StatusItem(
                    level="WARNING",
                    title="Drugi alert",
                    message="Drugi komunikat.",
                    priority=80,
                ),
                StatusItem(
                    level="INFO",
                    title="Trzeci alert",
                    message="Trzeci komunikat.",
                    priority=70,
                ),
                StatusItem(
                    level="INFO",
                    title="Czwarty alert",
                    message="Czwarty komunikat.",
                    priority=60,
                ),
            ),
        )

        widget._render_status(result)

        self.assertEqual(
            widget.details_var.get(),
            (
                "• Pierwszy alert\n"
                "• Drugi alert\n"
                "• Trzeci alert"
            ),
        )
        self.assertNotIn(
            "Czwarty alert",
            widget.details_var.get(),
        )


if __name__ == "__main__":
    unittest.main()
