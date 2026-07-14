"""Testy Centrum Dowodzenia Inwestora 4.0."""

import tkinter as tk
import unittest

from app.dashboard.dashboard import DashboardFrame
from app.intelligence.priority_engine import PriorityEngine


class DashboardFrameTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Brak środowiska graficznego: {exc}")

    def tearDown(self):
        if hasattr(self, "root"):
            self.root.destroy()

    def test_dashboard_contains_status_widget(self):
        dashboard = DashboardFrame(
            self.root,
            priority_engine=PriorityEngine(),
        )

        self.assertIsNotNone(dashboard.status_widget)
        self.assertEqual(
            dashboard.status_widget.message_var.get(),
            "Brak zdarzeń wymagających uwagi.",
        )


if __name__ == "__main__":
    unittest.main()
