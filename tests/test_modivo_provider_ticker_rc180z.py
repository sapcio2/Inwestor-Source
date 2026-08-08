import unittest
from app.market.provider_tickers import resolve_provider_ticker

class T(unittest.TestCase):
    def test_mdv_live(self):
        self.assertEqual(resolve_provider_ticker("MDV","","GPW"),"MDV.WA")

    def test_ccc_legacy_alias(self):
        self.assertEqual(resolve_provider_ticker("CCC","","GPW"),"MDV.WA")
        self.assertEqual(resolve_provider_ticker("CCC","CCC.PL","GPW"),"MDV.WA")

if __name__=="__main__":
    unittest.main()
