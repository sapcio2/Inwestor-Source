from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


SNAPSHOT = {
    "generated_at": "2026-08-02T12:00:00+00:00",
    "ranking": {
        "portfolio_score": 78,
        "priority": "Obserwuj PKO.",
        "insights": [
            {
                "ticker": "PKO",
                "name": "PKO BP",
                "market": "GPW",
                "score": 86,
                "confidence": 90,
                "risk": "LOW",
                "buy_strength": 88,
                "sell_strength": 12,
                "reasons": ["Silna ocena portfela."],
            }
        ],
    },
    "decision_items": [
        {
            "ticker": "PKO",
            "name": "PKO BP",
            "market": "GPW",
            "recommendation": "BUY",
            "score": 86,
            "confidence": 90,
            "risk": "LOW",
            "priority": 1,
            "current_price": 64.50,
            "fair_value": 75.00,
            "margin_of_safety_pct": 16.28,
            "buy_strength": 88,
            "sell_strength": 12,
            "explanation": "Kompletny model decyzji.",
            "positive_factors": ["Silna ocena portfela."],
            "negative_factors": [],
            "next_action": "Obserwuj poziom wejścia.",
        }
    ],
    "action_recommendation": {
        "ticker": "PKO",
        "action": "KUP",
        "status": "READY",
        "suggested_quantity": 30,
        "estimated_cost": 1950.0,
        "entry_from": 63.0,
        "entry_to": 65.0,
        "max_entry": 65.0,
        "stop_loss": 59.5,
        "take_profit": 72.0,
        "buy_strength": 88,
        "confidence": 90,
        "risk": "LOW",
        "priority": 99,
        "reasons": ["Kompletny plan."],
        "warnings": [],
    },
    "portfolio_health": {
        "overall_score": 69,
        "risk_score": 30,
        "risk_level": "LOW",
        "diversification_score": 72,
        "cash_score": 44,
        "concentration_score": 88,
        "sector_score": 50,
        "market_score": 94,
        "currency_score": 94,
        "cash_pct": 0.67,
        "largest_position_ticker": "PKO",
        "largest_position_pct": 15.56,
        "largest_market": "GPW",
        "largest_market_pct": 85.2,
        "largest_currency": "PLN",
        "largest_currency_pct": 85.2,
        "sector_data_coverage_pct": 0.0,
        "alerts": [
            {
                "code": "LOW_CASH",
                "severity": "HIGH",
                "title": "Niski poziom gotówki",
                "message": "Wolna gotówka stanowi mniej niż 5% portfela.",
                "ticker": "",
                "value": 0.67,
                "threshold": 5.0,
            }
        ],
        "recommendations": [
            {
                "code": "BUILD_CASH_BUFFER",
                "priority": 90,
                "title": "Odbuduj bufor gotówkowy",
                "action": "Ogranicz nowe zakupy.",
                "reason": "Niski poziom gotówki.",
                "ticker": "",
            }
        ],
    },
    "recommendation": {
        "level": "BUY",
        "score": 84,
        "confidence": 88,
        "risk": "LOW",
        "summary": "Rozważ zakup.",
        "next_action": "Sprawdź poziom wejścia.",
        "reasons": ["Dobre warunki."],
        "warnings": [],
        "rule_impacts": [
            {
                "rule_name": "Cash",
                "raw_score": -10,
                "weight": 0.5,
                "weighted_score": -5,
            }
        ],
    },
}


class FakeAPI:
    calls = []
    closed = 0

    def dashboard_snapshot(self, *, force_refresh=False, user_id=None):
        type(self).calls.append(force_refresh)
        return SNAPSHOT

    def close(self):
        type(self).closed += 1


class BackendDecisionCenterTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.calls = []
        FakeAPI.closed = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_list_returns_typed_contract(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/decision-center",
                params={"force_refresh": "true"},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["portfolio_score"], 78)
        self.assertEqual(data["summary"]["buy"], 1)
        self.assertEqual(data["items"][0]["ticker"], "PKO")
        self.assertEqual(data["items"][0]["recommendation"], "BUY")
        self.assertEqual(
            data["recommendation"]["readiness_score"],
            84,
        )
        self.assertNotIn("score", data["recommendation"])
        self.assertEqual(
            data["recommendation"]["rule_impacts"][0][
                "weighted_score"
            ],
            -5,
        )
        self.assertEqual(
            data["action_plan"]["ticker"],
            "PKO",
        )
        self.assertEqual(
            data["action_plan"]["status"],
            "READY",
        )
        self.assertEqual(
            data["action_plan"]["suggested_quantity"],
            30,
        )
        self.assertEqual(
            data["items"][0]["current_price"],
            64.50,
        )
        self.assertEqual(
            data["items"][0]["fair_value"],
            75.00,
        )
        self.assertEqual(
            data["items"][0]["buy_strength"],
            88,
        )
        self.assertEqual(
            data["portfolio_health"]["overall_score"],
            69,
        )
        self.assertEqual(
            data["portfolio_health"]["risk_level"],
            "LOW",
        )
        self.assertEqual(
            data["portfolio_health"]["alerts"][0]["code"],
            "LOW_CASH",
        )
        self.assertEqual(
            data["portfolio_health"]["recommendations"][0]["priority"],
            90,
        )
        self.assertEqual(FakeAPI.calls, [True])
        self.assertEqual(FakeAPI.closed, 1)

    def test_item_is_case_insensitive(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/decision-center/pko")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["ticker"], "PKO")

    def test_missing_item_returns_404(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/decision-center/ABC")

        self.assertEqual(response.status_code, 404)

    def test_openapi_contract(self):
        schema = self.app.openapi()
        list_operation = schema["paths"][
            "/api/v1/decision-center"
        ]["get"]
        item_operation = schema["paths"][
            "/api/v1/decision-center/{ticker}"
        ]["get"]

        self.assertEqual(
            list_operation["operationId"],
            "decision_center.list",
        )
        self.assertEqual(
            item_operation["operationId"],
            "decision_center.item",
        )
        self.assertEqual(
            list_operation["responses"]["200"]["content"][
                "application/json"
            ]["schema"]["$ref"],
            "#/components/schemas/DecisionCenterResponse",
        )
