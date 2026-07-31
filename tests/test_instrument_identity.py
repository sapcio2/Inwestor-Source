import unittest

from app.core.instrument_identity import (
    InstrumentIdentity,
    instrument_identity,
    instrument_key,
    is_market_collision,
    normalize_market,
    normalize_ticker,
    parse_instrument_key,
    same_instrument,
    same_market,
    same_ticker,
)


class InstrumentIdentityTests(unittest.TestCase):
    def test_normalize_ticker(self):
        self.assertEqual(normalize_ticker("  bdx  "), "BDX")
        self.assertEqual(normalize_ticker(None), "")

    def test_normalize_market(self):
        self.assertEqual(normalize_market("  gpw  "), "GPW")
        self.assertEqual(normalize_market(None), "")

    def test_identity_normalizes_values(self):
        identity = InstrumentIdentity(
            market=" gpw ",
            ticker=" bdx ",
        )

        self.assertEqual(identity.market, "GPW")
        self.assertEqual(identity.ticker, "BDX")
        self.assertEqual(identity.key, "GPW:BDX")
        self.assertEqual(str(identity), "GPW:BDX")

    def test_instrument_key(self):
        self.assertEqual(
            instrument_key("bdx", "usa"),
            "USA:BDX",
        )

    def test_parse_instrument_key(self):
        identity = parse_instrument_key(" gpw:bdx ")

        self.assertEqual(
            identity,
            InstrumentIdentity(
                market="GPW",
                ticker="BDX",
            ),
        )

    def test_parse_rejects_invalid_format(self):
        invalid_values = (
            "",
            "BDX",
            "GPW:",
            ":BDX",
            "GPW:BDX:EXTRA",
        )

        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_instrument_key(value)

    def test_identity_rejects_empty_market(self):
        with self.assertRaisesRegex(
            ValueError,
            "Rynek instrumentu",
        ):
            instrument_identity(
                ticker="BDX",
                market="",
            )

    def test_identity_rejects_empty_ticker(self):
        with self.assertRaisesRegex(
            ValueError,
            "Ticker instrumentu",
        ):
            instrument_identity(
                ticker="",
                market="GPW",
            )

    def test_same_instrument_accepts_case_and_whitespace(self):
        self.assertTrue(
            same_instrument(
                first_ticker=" bdx ",
                first_market=" gpw ",
                second_ticker="BDX",
                second_market="GPW",
            )
        )

    def test_same_ticker_on_different_markets_is_not_same_instrument(self):
        self.assertFalse(
            same_instrument(
                first_ticker="BDX",
                first_market="GPW",
                second_ticker="BDX",
                second_market="USA",
            )
        )

    def test_same_instrument_returns_false_for_missing_identity(self):
        self.assertFalse(
            same_instrument(
                first_ticker="BDX",
                first_market="",
                second_ticker="BDX",
                second_market="GPW",
            )
        )

    def test_same_ticker(self):
        self.assertTrue(same_ticker(" bdx ", "BDX"))
        self.assertFalse(same_ticker("", "BDX"))

    def test_same_market(self):
        self.assertTrue(same_market(" gpw ", "GPW"))
        self.assertFalse(same_market("GPW", "USA"))
        self.assertFalse(same_market("", "USA"))

    def test_market_collision_for_bdx(self):
        self.assertTrue(
            is_market_collision(
                existing_ticker="BDX",
                existing_market="GPW",
                candidate_ticker="BDX",
                candidate_market="USA",
            )
        )

    def test_no_collision_for_same_instrument(self):
        self.assertFalse(
            is_market_collision(
                existing_ticker="PEP",
                existing_market="USA",
                candidate_ticker="pep",
                candidate_market="usa",
            )
        )

    def test_no_collision_for_different_tickers(self):
        self.assertFalse(
            is_market_collision(
                existing_ticker="TXT",
                existing_market="GPW",
                candidate_ticker="STX",
                candidate_market="USA",
            )
        )

    def test_known_cross_market_collisions(self):
        collisions = (
            ("BDX", "GPW", "BDX", "USA"),
            ("ICE", "GPW", "ICE", "USA"),
            ("PEP", "GPW", "PEP", "USA"),
            ("STX", "GPW", "STX", "USA"),
            ("TXT", "GPW", "TXT", "USA"),
        )

        for (
            existing_ticker,
            existing_market,
            candidate_ticker,
            candidate_market,
        ) in collisions:
            with self.subTest(ticker=existing_ticker):
                self.assertTrue(
                    is_market_collision(
                        existing_ticker=existing_ticker,
                        existing_market=existing_market,
                        candidate_ticker=candidate_ticker,
                        candidate_market=candidate_market,
                    )
                )


if __name__ == "__main__":
    unittest.main()
