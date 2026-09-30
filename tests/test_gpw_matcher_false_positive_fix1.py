import unittest
from app.services.gpw_report_publication import _company_matches, _watchlist_company_matches

class GpwMatcherFalsePositiveFix1Tests(unittest.TestCase):
    def assertBoth(self, expected, title, ticker, company, url=""):
        self.assertEqual(expected, _company_matches(title, ticker, company, url))
        self.assertEqual(expected, _watchlist_company_matches(title, ticker, company))

    def test_rejects_creotech_cross_matches(self):
        self.assertBoth(False, "Creotech Quantum S.A.: P /2026: formularz raportu półrocznego", "CRI", "Creotech Instruments SA")
        self.assertBoth(False, "CREOTECH INSTRUMENTS S.A.: P /2026: formularz raportu półrocznego", "CRQ", "Creotech Quantum SA")

    def test_accepts_correct_creotech_issuers(self):
        self.assertBoth(True, "CREOTECH INSTRUMENTS S.A.: P /2026: formularz raportu półrocznego", "CRI", "Creotech Instruments SA")
        self.assertBoth(True, "Creotech Quantum S.A.: P /2026: formularz raportu półrocznego", "CRQ", "Creotech Quantum SA")

    def test_rejects_ci_games_false_matches(self):
        for title in ("GAMES OPERATORS S.A.: P /2026: formularz raportu półrocznego", "MOVIE GAMES S.A.: Wyniki finansowe PSr /2026", "3R Games S.A.: P /2026: formularz raportu półrocznego", "3R Games S.A.: Wstępne wyniki finansowe Spółki za I półrocze 2026 r."):
            with self.subTest(title=title):
                self.assertBoth(False, title, "CIG", "CI Games SE")

    def test_accepts_ci_games_own_issuer(self):
        self.assertBoth(True, "CI GAMES SE: Wyniki finansowe PSr /2026", "CIG", "CI Games SE")

    def test_preserves_atm_grupa(self):
        self.assertBoth(True, "ATMGRUPA: Wyniki finansowe PSr /2026", "ATG", "ATM Grupa SA")

    def test_preserves_tauron_alias(self):
        self.assertBoth(True, "TAURONPE: Wyniki finansowe PSr /2026", "TPE", "Tauron")
        self.assertBoth(True, "TAURONPE: Wyniki finansowe PSr /2026", "TPE", "Tauron PE SA")

    def test_preserves_existing_watchlist_cases(self):
        self.assertTrue(_watchlist_company_matches("VOTUM S.A.: Wyniki finansowe PSr /2026", "VOT", "Votum"))
        self.assertTrue(_watchlist_company_matches("Rex Concepts S.A.: Wyniki finansowe PSr /2026", "REX", "Rex Concepts"))
        self.assertTrue(_watchlist_company_matches("BUMECH DEFENSE PARTNERS S.A.: Wyniki finansowe PSr /2026", "BMC", "Bumech"))
        self.assertFalse(_watchlist_company_matches("BUMECH DEFENSE PARTNERS S.A.: Wyniki finansowe PSr /2026", "APR", "Auto Partner"))

if __name__ == '__main__': unittest.main(verbosity=2)
