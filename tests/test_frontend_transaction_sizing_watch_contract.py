from pathlib import Path
import unittest


class FrontendTransactionSizingWatchContractTests(unittest.TestCase):
    def test_watch_mode_shows_cash_diagnostics(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "WATCH:",
            "BLOCKED:",
            "INSUFFICIENT_DATA:",
            "Dostępna gotówka",
            "Wymagany bufor",
            "Brakuje",
            "Bezpieczna transza",
            "missing_cash_to_start_purchase",
            "required_cash_buffer_amount",
            "max_affordable_amount",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
