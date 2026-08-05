"""Testy Centrum Dowodzenia Inwestora 4.0."""

import unittest

from app.dashboard.dashboard import DashboardFrame
from app.intelligence.priority_engine import PriorityEngine
from tests.tk_test_support import TkTestCaseMixin


class DashboardFrameTests(TkTestCaseMixin, unittest.TestCase):
    def setUp(self):
        self.create_test_root()
        self.dashboard = None

    def tearDown(self):
        self.cleanup_tk(self.dashboard)

    def test_dashboard_contains_status_widget(self):
        self.dashboard = DashboardFrame(
            self.root,
            priority_engine=PriorityEngine(),
        )

        self.assertIsNotNone(self.dashboard.status_widget)
        self.assertEqual(
            self.dashboard.status_widget.message_var.get(),
            "Brak zdarzeń wymagających uwagi.",
        )


if __name__ == "__main__":
    unittest.main()
