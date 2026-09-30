import unittest
from pathlib import Path

class PepsiCoRemoveFix1Tests(unittest.TestCase):
    def test_pepsico_removed_from_builtin_groups(self):
        root = Path("app/data/watchlist_groups")
        for name in ("sp500.py", "dividend.py", "nasdaq100.py"):
            text = (root / name).read_text(encoding="utf-8")
            offending = [
                line for line in text.splitlines()
                if "PEP" in line and "PepsiCo" in line
            ]
            self.assertEqual(offending, [], f"{name}: {offending}")

    def test_polenergia_pep_remains_in_mwig40(self):
        text = Path("app/data/watchlist_groups/mwig40.py").read_text(encoding="utf-8")
        self.assertIn('GroupCompany("PEP", "Polenergia", "GPW", "PLN")', text)

if __name__ == "__main__":
    unittest.main()
