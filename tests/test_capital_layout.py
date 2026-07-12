from __future__ import annotations

from pathlib import Path
import unittest


class CapitalLayoutTests(unittest.TestCase):
    def test_justification_panel_is_resizable_and_scrollable(self):
        source = (
            Path(__file__).resolve().parents[1]
            / "app"
            / "ui"
            / "capital_management_tab.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            'ttk.Panedwindow(self.sizing_page, orient="vertical")',
            source,
        )
        self.assertIn(
            'command=self.details.yview',
            source,
        )


if __name__ == "__main__":
    unittest.main()
