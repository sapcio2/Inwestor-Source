\
from __future__ import annotations

import unittest
from unittest.mock import patch

from app.backend.portfolio_financial_health import (
    _position_universe,
    portfolio_financial_health,
)


class FinancialHealthUserContextRC1140cFix41Tests(unittest.TestCase):
    def test_position_universe_accepts_user_id(self):
        with patch(
            "app.backend.portfolio_financial_health.valued_positions",
            return_value=[],
        ) as valued:
            result = _position_universe(object(), user_id=9)

        valued.assert_called_once_with(unittest.mock.ANY, user_id=9)
        self.assertEqual(result, [])

    def test_public_financial_health_accepts_user_id(self):
        with patch(
            "app.backend.portfolio_financial_health._position_universe",
            return_value=[],
        ) as universe:
            result = portfolio_financial_health(object(), user_id=9)

        universe.assert_called_once_with(unittest.mock.ANY, user_id=9)
        self.assertEqual(result["position_count"], 0)

    def test_legacy_calls_without_user_id_still_work(self):
        with patch(
            "app.backend.portfolio_financial_health._position_universe",
            return_value=[],
        ):
            result = portfolio_financial_health(object())

        self.assertEqual(result["position_count"], 0)


if __name__ == "__main__":
    unittest.main()
