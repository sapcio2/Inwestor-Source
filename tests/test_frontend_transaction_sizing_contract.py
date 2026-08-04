from pathlib import Path
import unittest


class FrontendTransactionSizingContractTests(unittest.TestCase):
    def test_ai_advisor_renders_transaction_sizing(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "renderTransactionSizing",
            "transaction_sizing",
            "Proponowana transakcja",
            "suggested_quantity",
            "suggested_amount",
            "cash_pct_after_purchase",
            "position_weight_after_pct",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
