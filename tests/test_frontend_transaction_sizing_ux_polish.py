from pathlib import Path
import unittest


class FrontendTransactionSizingUXPolishTests(unittest.TestCase):
    def test_decision_card_uses_clear_labels_and_zero_safe_numbering(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            'Number(sizing.required_cash_buffer_amount || 0)',
            'Number(sizing.max_affordable_amount || 0)',
            'Number(sizing.missing_cash_to_start_purchase || 0)',
            "Wymagany bufor",
            "Brakuje",
            "Bezpieczna transza",
            "Pokaż szczegóły",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
