from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


SNAPSHOT = {
    "generated_at": "2026-08-03T16:00:00+00:00",
    "portfolio_health": {
        "overall_score": 69,
        "risk_score": 30,
        "risk_level": "LOW",
        "diversification_score": 72,
        "cash_score": 44,
        "concentration_score": 88,
        "cash_pct": 0.66,
        "largest_position_ticker": "PKO",
        "largest_position_pct": 15.4,
        "largest_market": "GPW",
        "largest_market_pct": 84.9,
        "largest_currency": "PLN",
        "largest_currency_pct": 84.9,
        "sector_data_coverage_pct": 0.0,
        "alerts": [
            {
                "code": "LOW_CASH",
                "severity": "HIGH",
                "title": "Niski poziom gotówki",
                "message": "Wolna gotówka stanowi mniej niż 5% portfela.",
                "ticker": "",
                "value": 0.66,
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
    "market_context": {
        "breadth": {
            "state": "BROAD_STRENGTH",
            "confidence": 90,
            "advances": 70,
            "declines": 20,
            "unchanged": 10,
            "advancing_pct": 70.0,
            "above_ma_pct": 68.0,
            "summary": "Szeroki rynek potwierdza siłę trendu.",
            "source": "TEST_BREADTH",
        },
        "regime": {
            "regime": "STRONG_BULL",
            "confidence": 95,
            "summary": "Silny rynek byka.",
            "recommended_exposure_pct": 90,
            "position_size_pct": 100,
            "cash_target_min_pct": 10,
            "cash_target_max_pct": 20,
            "buy_policy": "Realizuj najlepsze gotowe plany.",
            "risk_multiplier": 1.0,
            "source": "MARKET_CONTEXT",
        }
    },
    "ai_advisor": {
        "headline": "Odbuduj bufor gotówkowy przed kolejnymi zakupami",
        "summary": (
            "Portfel pozostaje operacyjnie ograniczony, ponieważ "
            "wolna gotówka stanowi jedynie 0.66% jego wartości. "
            "Ogranicz nowe zakupy. Najlepszą okazją pozostaje OPM, "
            "jednak realizację należy odłożyć do czasu usunięcia "
            "wskazanej blokady."
        ),
        "primary": {
            "priority": 90,
            "category": "STRATEGY",
            "title": "Odbuduj bufor gotówkowy przed kolejnymi zakupami",
            "summary": "Ogranicz nowe zakupy.",
            "reason": "Niski poziom gotówki.",
            "action": "Ogranicz nowe zakupy.",
            "expected_impact": 8,
            "affected_ticker": "",
            "confidence": 90,
            "blocking_issue": "",
            "source_code": "STRATEGY_BUILD_CASH_BUFFER",
        },
        "opportunity": {
            "priority": 84,
            "category": "OPPORTUNITY",
            "title": "Obserwuj OPM, ale nie kupuj teraz",
            "summary": "OPM pozostaje najlepszą okazją.",
            "reason": "OPM: Score 84/100, pewność 100%, ryzyko LOW.",
            "action": "Usuń problem blokujący.",
            "expected_impact": 0,
            "affected_ticker": "OPM",
            "confidence": 100,
            "blocking_issue": (
                "Krytycznie niski poziom wolnej gotówki "
                "(0.66% portfela)."
            ),
            "source_code": "BLOCKED_OPPORTUNITY",
        },
        "risk": {
            "priority": 98,
            "category": "RISK",
            "title": "Największe ryzyko: Niski poziom gotówki",
            "summary": "Wolna gotówka stanowi mniej niż 5% portfela.",
            "reason": "Wolna gotówka stanowi mniej niż 5% portfela.",
            "action": "Wstrzymaj nowe zakupy i odbuduj bufor gotówkowy.",
            "expected_impact": 8,
            "affected_ticker": "",
            "confidence": 95,
            "blocking_issue": "",
            "source_code": "LOW_CASH",
        },
        "recommendations": [
            {
                "priority": 98,
                "category": "RISK",
                "title": "Największe ryzyko",
                "summary": "Niska gotówka.",
                "reason": "Niska gotówka.",
                "action": "Wstrzymaj zakupy.",
                "expected_impact": 8,
                "affected_ticker": "",
                "confidence": 95,
                "blocking_issue": "",
                "source_code": "LOW_CASH",
            },
            {
                "priority": 84,
                "category": "OPPORTUNITY",
                "title": "Obserwuj OPM",
                "summary": "Najlepsza okazja.",
                "reason": "Score 84.",
                "action": "Poczekaj na gotówkę.",
                "expected_impact": 0,
                "affected_ticker": "OPM",
                "confidence": 100,
                "blocking_issue": "Krytycznie niski poziom gotówki.",
                "source_code": "BLOCKED_OPPORTUNITY",
            },
        ],
    },
}


class FakeAPI:
    calls = []
    closed = 0

    def dashboard_snapshot(self, *, force_refresh=False, **kwargs):
        type(self).calls.append(force_refresh)
        return SNAPSHOT

    def close(self):
        type(self).closed += 1


class BackendAIAdvisorTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.calls = []
        FakeAPI.closed = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_report_returns_typed_contract(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/ai-advisor",
                params={"force_refresh": "true"},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertEqual(
            data["headline"],
            "Odbuduj bufor gotówkowy przed kolejnymi zakupami",
        )
        self.assertEqual(
            data["primary_decision"]["source_code"],
            "STRATEGY_BUILD_CASH_BUFFER",
        )
        self.assertIn("0.66%", data["summary"])
        self.assertIn("OPM", data["summary"])
        self.assertEqual(
            data["best_opportunity"]["affected_ticker"],
            "OPM",
        )
        self.assertEqual(
            data["best_opportunity"]["source_code"],
            "BLOCKED_OPPORTUNITY",
        )
        self.assertEqual(
            data["largest_risk"]["expected_impact"],
            8,
        )
        self.assertEqual(
            data["recommendations"][0]["priority"],
            98,
        )
        self.assertEqual(
            data["portfolio_health"]["overall_score"],
            69,
        )
        self.assertEqual(
            data["portfolio_health"]["alerts"][0]["code"],
            "LOW_CASH",
        )
        self.assertEqual(
            data["market_breadth"]["state"],
            "BROAD_STRENGTH",
        )
        self.assertEqual(
            data["market_breadth"]["source"],
            "TEST_BREADTH",
        )
        self.assertEqual(
            data["market_regime"]["regime"],
            "STRONG_BULL",
        )
        self.assertEqual(
            data["market_regime"]["position_size_pct"],
            100,
        )
        self.assertEqual(FakeAPI.calls, [True])
        self.assertEqual(FakeAPI.closed, 1)

    def test_missing_advisor_returns_stable_empty_report(self):
        class EmptyAPI(FakeAPI):
            def dashboard_snapshot(self, *, force_refresh=False, **kwargs):
                return {
                    "generated_at": "2026-08-03T16:00:00+00:00",
                    "portfolio_health": None,
                    "ai_advisor": None,
                }

        app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=EmptyAPI,
            initialize_runtime=False,
        )

        with TestClient(app) as client:
            response = client.get("/api/v1/ai-advisor")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["headline"], "Brak raportu AI Advisor")
        self.assertIsNone(data["primary_decision"])
        self.assertIsNone(data["best_opportunity"])
        self.assertIsNone(data["largest_risk"])
        self.assertEqual(data["recommendations"], [])

    def test_api_resource_is_closed(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/ai-advisor")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(FakeAPI.closed, 1)


if __name__ == "__main__":
    unittest.main()
