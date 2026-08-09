from __future__ import annotations

import unittest

from app.backend.fair_value import _models, _rerating_target


class FairValueReratingGuardTests(unittest.TestCase):
    def test_no_history_uses_partial_upward_convergence(self):
        target, convergence = _rerating_target(2.87, 10.50, 0)
        self.assertAlmostEqual(convergence, 0.35)
        self.assertAlmostEqual(target, 2.87 + (10.50 - 2.87) * 0.35)

    def test_three_annual_reports_allow_full_convergence(self):
        target, convergence = _rerating_target(2.87, 10.50, 3)
        self.assertEqual(convergence, 1.0)
        self.assertAlmostEqual(target, 10.50)

    def test_downward_calibration_is_not_weakened(self):
        target, convergence = _rerating_target(12.0, 8.0, 0)
        self.assertEqual(convergence, 1.0)
        self.assertEqual(target, 8.0)

    def test_kgn_like_case_no_longer_assumes_full_sector_rerating(self):
        row = {
            "sector": "Utilities",
            "industry": "Utilities - Regulated Electric",
            "pe": 2.8744266,
            "pb": 0.3652305,
            "ev_ebitda": 2.018,
            "roe": 13.755,
            "earnings_growth": 67.5,
            "free_cash_flow": -101651872.0,
            "market_cap": 1026610048.0,
        }
        models, warnings = _models(row, 70.0, annual_statement_count=0)
        values = {item["model"]: item["fair_value"] for item in models}
        self.assertLess(values["EARNINGS_MULTIPLE"], 150.0)
        self.assertLess(values["BOOK_VALUE"], 130.0)
        self.assertLess(values["EV_EBITDA"], 130.0)
        self.assertTrue(any("[CALIBRATION]" in item for item in warnings))

    def test_history_increases_convergence_monotonically(self):
        targets = [_rerating_target(3.0, 10.0, count)[0] for count in (0, 1, 2, 3)]
        self.assertEqual(targets, sorted(targets))
        self.assertLess(targets[0], targets[-1])


if __name__ == "__main__":
    unittest.main()
