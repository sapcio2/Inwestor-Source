from __future__ import annotations

import unittest

from app.services.gpw_report_metrics import _bankier_symbol


class VOTFix4BankierSymbolTests(unittest.TestCase):
    def test_vot_uses_ticker_not_issuer_name(self):
        self.assertEqual(
            _bankier_symbol(
                ticker="VOT",
                publication_title="VOTUM S.A.: Wyniki finansowe PSr /2026",
            ),
            "VOT",
        )

    def test_ticker_is_normalized(self):
        self.assertEqual(
            _bankier_symbol(
                ticker=" ale.pl ",
                publication_title="ALLEGRO.EU S.A.: Wyniki finansowe PSr /2026",
            ),
            "ALEPL",
        )

    def test_missing_ticker_keeps_title_fallback(self):
        self.assertEqual(
            _bankier_symbol(
                ticker="",
                publication_title="VOTUM S.A.: Wyniki finansowe PSr /2026",
            ),
            "VOTUMSA",
        )


if __name__ == "__main__":
    unittest.main()
