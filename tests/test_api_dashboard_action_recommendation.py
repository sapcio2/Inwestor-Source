from dataclasses import dataclass
import unittest
from unittest.mock import patch

from app.api.internal import InwestorAPI


class FakeConnection:
    def execute(self, *args, **kwargs):
        return self

    def fetchone(self):
        return {"version": 0}

    def close(self):
        pass


@dataclass(frozen=True, slots=True)
class FakeActionRecommendation:
    ticker: str
    action: str
    status: str
    suggested_quantity: int
    estimated_cost: float
    entry_from: float | None
    entry_to: float | None
    max_entry: float | None
    stop_loss: float | None
    take_profit: float | None
    buy_strength: int
    confidence: int
    risk: str
    priority: int
    reasons: tuple[str, ...]
    warnings: tuple[str, ...]


class DashboardSnapshotActionRecommendationTests(unittest.TestCase):
    def test_dashboard_snapshot_keeps_action_recommendation(self):
        action_recommendation = FakeActionRecommendation(
            ticker="PZU",
            action="LIMIT / OBSERWUJ",
            status="READY",
            suggested_quantity=2,
            estimated_cost=142.16,
            entry_from=62.0,
            entry_to=67.5,
            max_entry=67.5,
            stop_loss=56.0,
            take_profit=80.0,
            buy_strength=85,
            confidence=80,
            risk="LOW",
            priority=98,
            reasons=("Silna ocena techniczna.",),
            warnings=(),
        )

        @dataclass(frozen=True, slots=True)
        class FakeDashboardData:
            is_complete: bool = True
            errors: tuple[str, ...] = ()
            summary: object | None = None
            positions: tuple[object, ...] = ()
            ranking: object | None = None
            purchase_plan: dict = None
            recommendation: object | None = None
            action_recommendation: object | None = None
            decision_items: tuple[object, ...] = ()
            portfolio_health: object | None = None
            ai_advisor: object | None = None
            market_context: object | None = None
            decisions: tuple[object, ...] = ()
            events: tuple[object, ...] = ()
            status: object | None = None

            def __post_init__(self):
                if self.purchase_plan is None:
                    object.__setattr__(self, "purchase_plan", {})

        portfolio_health = {
            "overall_score": 72,
            "risk_score": 38,
            "risk_level": "MEDIUM",
            "diversification_score": 65,
            "cash_score": 80,
            "alerts": [
                {
                    "code": "MARKET_CONCENTRATION",
                    "severity": "MEDIUM",
                }
            ],
            "recommendations": [],
        }

        ai_advisor = {
            "headline": "Odbuduj bufor gotówkowy",
            "summary": "Wstrzymaj nowe zakupy.",
            "primary": {
                "priority": 98,
                "category": "RISK",
                "title": "Największe ryzyko",
            },
            "opportunity": None,
            "risk": None,
            "recommendations": [],
        }

        market_context = {
            "market_phase": "NEUTRAL",
            "confidence": 50,
            "trend": "SIDEWAYS",
            "volatility": "UNKNOWN",
            "buying_environment": "SELECTIVE",
            "summary": "Nowe zakupy wykonuj selektywnie.",
            "source": "FOUNDATION",
            "benchmark": "",
            "change_1d_pct": None,
            "change_20d_pct": None,
            "volatility_pct": None,
        }

        dashboard_data = FakeDashboardData(
            action_recommendation=action_recommendation,
            portfolio_health=portfolio_health,
            ai_advisor=ai_advisor,
            market_context=market_context,
        )

        with (
            patch(
                "app.api.internal.init_schema",
                return_value=None,
            ),
            patch(
                "app.api.internal.dashboard_intelligence.build",
                return_value=dashboard_data,
            ) as build_mock,
        ):
            api = InwestorAPI(connection=FakeConnection())
            result = api.dashboard_snapshot(
                force_refresh=True,
            )

        build_mock.assert_called_once_with(
            force_refresh=True,
        )
        self.assertIn(
            "action_recommendation",
            result,
        )
        self.assertEqual(
            result["action_recommendation"]["ticker"],
            "PZU",
        )
        self.assertEqual(
            result["action_recommendation"]["status"],
            "READY",
        )
        self.assertEqual(
            result["action_recommendation"][
                "suggested_quantity"
            ],
            2,
        )
        self.assertEqual(
            result["action_recommendation"]["reasons"],
            ["Silna ocena techniczna."],
        )
        self.assertEqual(
            result["action_recommendation"]["warnings"],
            [],
        )
        self.assertIn(
            "portfolio_health",
            result,
        )
        self.assertEqual(
            result["portfolio_health"]["overall_score"],
            72,
        )
        self.assertEqual(
            result["portfolio_health"]["risk_level"],
            "MEDIUM",
        )
        self.assertEqual(
            result["portfolio_health"]["alerts"][0]["code"],
            "MARKET_CONCENTRATION",
        )
        self.assertIn("ai_advisor", result)
        self.assertEqual(
            result["ai_advisor"]["headline"],
            "Odbuduj bufor gotówkowy",
        )
        self.assertEqual(
            result["ai_advisor"]["primary"]["priority"],
            98,
        )
        self.assertEqual(
            result["market_context"]["market_phase"],
            "NEUTRAL",
        )
        self.assertEqual(
            result["market_context"]["buying_environment"],
            "SELECTIVE",
        )


if __name__ == "__main__":
    unittest.main()
