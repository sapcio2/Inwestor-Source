from __future__ import annotations

import tkinter as tk
import unittest

from app.dashboard.widgets.central_decision_panel import (
    CentralDecisionPanel,
)


class CentralDecisionPanelLayoutTests(unittest.TestCase):
    """Regresja struktury RC1.30.0b.2a."""

    def setUp(self):
        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Tk niedostępny: {exc}")

        self.panel = CentralDecisionPanel(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        if hasattr(self, "root"):
            self.root.destroy()

    def test_panel_uses_ai_command_center_title(self):
        self.assertEqual(
            self.panel.cget("text"),
            "🤖 AI Command Center",
        )
        self.assertEqual(
            self.panel.command_title_label.cget("text"),
            "🤖 AI COMMAND CENTER",
        )
        self.assertEqual(
            self.panel.command_subtitle_label.cget("text"),
            "Strategia inwestycyjna na dziś",
        )

    def test_layout_contains_explainability_placeholders(self):
        self.assertEqual(
            self.panel.confidence_caption_label.cget("text"),
            "PEWNOŚĆ AI",
        )
        self.assertEqual(
            self.panel.risk_caption_label.cget("text"),
            "RYZYKO",
        )
        self.assertEqual(
            self.panel.confidence_value_label.cget("text"),
            "—",
        )
        self.assertEqual(
            self.panel.risk_value_label.cget("text"),
            "—",
        )

    def test_existing_refresh_targets_are_preserved(self):
        required_attributes = (
            "title_label",
            "score_label",
            "score_canvas",
            "score_status_label",
            "focus_ticker_label",
            "summary_caption",
            "summary_label",
            "priority_labels",
            "assistant_label",
        )

        for attribute in required_attributes:
            with self.subTest(attribute=attribute):
                self.assertTrue(hasattr(self.panel, attribute))

        self.assertEqual(len(self.panel.priority_labels), 3)


if __name__ == "__main__":
    unittest.main()
