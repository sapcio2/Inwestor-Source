from __future__ import annotations

import unittest

from app.dashboard.styles.decision_panel_style import DecisionPanelStyles


class DecisionPanelStyleIntegrationTests(unittest.TestCase):

    def test_style_factory_returns_safe_style(self):
        class Status:
            ok_fg = "ok"
            ok_bg = "ok_bg"
            attention_fg = "attention"
            attention_bg = "attention_bg"
            critical_fg = "critical"
            critical_bg = "critical_bg"
            info_fg = "info"
            info_bg = "info_bg"

        class Cards:
            action_bg = "action_bg"
            action_fg = "action_fg"
            important_bg = "important_bg"
            important_fg = "important_fg"
            critical_bg = "critical_bg"
            critical_fg = "critical_fg"
            assistant_bg = "assistant_bg"
            assistant_fg = "assistant_fg"

        styles = DecisionPanelStyles(Status(), Cards())

        self.assertEqual(styles.get("critical").foreground, "critical")
        self.assertEqual(styles.get("unknown").foreground, "info")


if __name__ == "__main__":
    unittest.main()
