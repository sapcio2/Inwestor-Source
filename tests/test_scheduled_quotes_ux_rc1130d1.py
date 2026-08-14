from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "app" / "frontend"


class ScheduledQuotesUXRC1130d1Tests(unittest.TestCase):
    def test_market_data_progress_respects_hidden_attribute(self):
        css = (FRONTEND / "styles.css").read_text(encoding="utf-8")
        self.assertIn(".market-data-progress[hidden]", css)
        self.assertIn("display: none !important", css)

    def test_market_data_view_explains_automatic_schedule(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        self.assertIn("Automatyczne odświeżanie", html)
        self.assertIn("GPW 09:00–17:10", html)
        self.assertIn("USA 15:30–22:00", html)
        self.assertIn("co 15 minut", html)

    def test_last_result_is_explicitly_manual(self):
        html = (FRONTEND / "index.html").read_text(encoding="utf-8")
        self.assertIn("Ostatni wynik ręcznej aktualizacji", html)
        self.assertIn("Brak ręcznej aktualizacji w tej sesji.", html)


if __name__ == "__main__":
    unittest.main()
