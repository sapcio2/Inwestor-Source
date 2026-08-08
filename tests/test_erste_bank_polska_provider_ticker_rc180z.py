import unittest
from app.market.provider_tickers import resolve_provider_ticker

class ErsteBankPolskaProviderTickerRC180ZTests(unittest.TestCase):
    def test_live_ebp_resolves_to_yahoo_gpw_symbol(self):
        self.assertEqual(
            resolve_provider_ticker("EBP", "", "GPW"),
            "EBP.WA",
        )

    def test_stale_ebs_alias_resolves_to_ebp_for_gpw(self):
        self.assertEqual(
            resolve_provider_ticker("EBS", "", "GPW"),
            "EBP.WA",
        )
        self.assertEqual(
            resolve_provider_ticker("EBS", "EBS.PL", "GPW"),
            "EBP.WA",
        )

    def test_ebs_alias_does_not_override_non_gpw_market(self):
        self.assertEqual(
            resolve_provider_ticker("EBS", "", "USA"),
            "EBS",
        )

    def test_modivo_alias_is_preserved(self):
        self.assertEqual(
            resolve_provider_ticker("CCC", "", "GPW"),
            "MDV.WA",
        )

if __name__ == "__main__":
    unittest.main()
