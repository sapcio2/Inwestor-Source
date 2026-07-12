from __future__ import annotations

import ast
from pathlib import Path
import unittest


class MainWindowValuationRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.path = (
            Path(__file__).resolve().parents[1]
            / "app"
            / "ui"
            / "main_window.py"
        )
        self.source = self.path.read_text(encoding="utf-8")
        self.tree = ast.parse(self.source)

    def test_valuation_page_is_registered(self):
        self.assertIn('"Wycena spółek"', self.source)
        self.assertIn('self._valuation()', self.source)

        page_list_found = False
        for node in ast.walk(self.tree):
            if isinstance(node, ast.For) and isinstance(node.iter, ast.List):
                values = [
                    element.value
                    for element in node.iter.elts
                    if isinstance(element, ast.Constant)
                    and isinstance(element.value, str)
                ]
                if "Dashboard" in values and "Wycena spółek" in values:
                    page_list_found = True
                    break

        self.assertTrue(
            page_list_found,
            "Wycena spółek musi znajdować się na liście stron tworzącej self.tabs.",
        )

    def test_valuation_initializer_is_safe(self):
        self.assertIn(
            'self.tabs.get("Wycena spółek")',
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
