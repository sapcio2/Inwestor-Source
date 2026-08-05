from pathlib import Path
import unittest


class FrontendTransactionSizingContractTests(unittest.TestCase):
    def test_ai_advisor_renders_transaction_decision(self):
        source = Path(
            "app/frontend/ai_advisor.js"
        ).read_text(encoding="utf-8")

        for token in (
            "transactionDecisionModel",
            "renderTransactionDecision",
            "transaction_sizing",
            "suggested_quantity",
            "suggested_amount",
            "cash_pct_after_purchase",
            "position_weight_after_pct",
            "KUP TERAZ",
            "POCZEKAJ",
            "NIE KUPUJ",
        ):
            self.assertIn(token, source)


if __name__ == "__main__":
    unittest.main()
