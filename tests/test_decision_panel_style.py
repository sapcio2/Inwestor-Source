from __future__ import annotations

import unittest

from app.dashboard.styles.decision_panel_style import (
    DecisionPanelStyles,
)


class DummyStatusColors:
    ok_fg = "ok"
    ok_bg = "ok_bg"
    attention_fg = "attention"
    attention_bg = "attention_bg"
    critical_fg = "critical"
    critical_bg = "critical_bg"
    info_fg = "info"
    info_bg = "info_bg"


class DummyCards:
    action_bg = "action_bg"
    action_fg = "action_fg"
    important_bg = "important_bg"
    important_fg = "important_fg"
    critical_bg = "critical_bg"
    critical_fg = "critical_fg"
    assistant_bg = "assistant_bg"
    assistant_fg = "assistant_fg"


class DecisionPanelStyleTests(unittest.TestCase):

    def setUp(self):
        self.styles = DecisionPanelStyles(
            DummyStatusColors(),
            DummyCards(),
        )

    def test_all_styles_exist(self):
        for key in (
            "ok",
            "attention",
            "critical",
            "info",
        ):
            with self.subTest(key=key):
                self.assertIsNotNone(
                    self.styles.get(key)
                )

    def test_unknown_style_returns_info(self):
        self.assertEqual(
            self.styles.get("unknown").foreground,
            "info",
        )


if __name__ == "__main__":
    unittest.main()
