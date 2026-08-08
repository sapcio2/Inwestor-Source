import unittest
from app.services.fundamentals import provider_symbol

class T(unittest.TestCase):
    def test_usa_xtb_suffix_is_removed(self):
        self.assertEqual(provider_symbol("NVDA","USA","NVDA.US"),"NVDA")
        self.assertEqual(provider_symbol("MSFT","usa","msft.us"),"MSFT")
        self.assertEqual(provider_symbol("AAPL","USA","AAPL.US"),"AAPL")

    def test_googc_alias_is_yahoo_goog(self):
        self.assertEqual(provider_symbol("GOOGC","USA","GOOGC.US"),"GOOG")

    def test_gpw_and_xetra_remain_market_specific(self):
        self.assertEqual(provider_symbol("PZU","GPW","PZU.PL"),"PZU.WA")
        self.assertEqual(provider_symbol("SAP","XETRA",""),"SAP.DE")

    def test_yahoo_native_usa_override_is_preserved(self):
        self.assertEqual(provider_symbol("BRK.B","USA","BRK-B"),"BRK-B")
