import unittest

from app.backend.financial_statement_provider import FinancialStatementTarget, yahoo_symbol


class FinancialStatementProviderTickerNormalizationRC180f2Tests(unittest.TestCase):
    def test_gpw_xtb_provider_ticker_pl_is_normalized_to_yahoo_wa(self):
        target = FinancialStatementTarget(
            market="GPW",
            ticker="PZU",
            provider_ticker="PZU.PL",
        )
        self.assertEqual(yahoo_symbol(target), "PZU.WA")

    def test_gpw_plain_ticker_still_uses_wa(self):
        target = FinancialStatementTarget(
            market="GPW",
            ticker="PZU",
            provider_ticker="",
        )
        self.assertEqual(yahoo_symbol(target), "PZU.WA")

    def test_explicit_yahoo_override_is_preserved(self):
        target = FinancialStatementTarget(
            market="GPW",
            ticker="PZU",
            provider_ticker="PZU.WA",
        )
        self.assertEqual(yahoo_symbol(target), "PZU.WA")

    def test_non_gpw_override_is_not_rewritten(self):
        target = FinancialStatementTarget(
            market="USA",
            ticker="BRK.B",
            provider_ticker="BRK-B",
        )
        self.assertEqual(yahoo_symbol(target), "BRK-B")

    def test_lowercase_xtb_override_is_normalized(self):
        target = FinancialStatementTarget(
            market="gpw",
            ticker="pzu",
            provider_ticker="pzu.pl",
        )
        self.assertEqual(yahoo_symbol(target), "PZU.WA")


if __name__ == "__main__":
    unittest.main()
