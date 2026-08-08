import unittest
from app.backend.financial_statement_provider import FinancialStatementTarget, yahoo_symbol

class T(unittest.TestCase):
    def test_usa_xtb_suffix_is_removed(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="USA",ticker="NVDA",provider_ticker="NVDA.US")),"NVDA")
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="USA",ticker="AAPL",provider_ticker="AAPL.US")),"AAPL")

    def test_googc_alias_is_normalized(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="USA",ticker="GOOGC",provider_ticker="GOOGC.US")),"GOOG")

    def test_existing_gpw_contract_survives(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="GPW",ticker="PZU",provider_ticker="PZU.PL")),"PZU.WA")

    def test_existing_usa_yahoo_override_survives(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="USA",ticker="BRK.B",provider_ticker="BRK-B")),"BRK-B")

    def test_xetra_plain_ticker_gets_de(self):
        self.assertEqual(yahoo_symbol(FinancialStatementTarget(market="XETRA",ticker="SAP")),"SAP.DE")
