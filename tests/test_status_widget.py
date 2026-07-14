"""Testy StatusWidget dla Inwestora 4.0."""

import tkinter as tk
import unittest

from app.dashboard.widgets.status_widget import StatusWidget
from app.intelligence.priority_engine import PriorityEngine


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


if __name__ == "__main__":
    unittest.main()
