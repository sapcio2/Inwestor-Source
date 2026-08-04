from pathlib import Path
import unittest


class FrontendTransactionSizingUXPolishTests(unittest.TestCase):
    def test_watch_uses_explicit_zero_and_clear_labels(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "required_cash_buffer_amount ?? 0",
            "max_affordable_amount ?? 0",
            "missing_cash_to_start_purchase ?? 0",
            "Wymagany bufor gotówki",
            "Brak do pełnej standardowej transzy",
            "Brakująca gotówka do rozpoczęcia zakupu",
            "missing_cash_for_standard_amount ?? 0",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
