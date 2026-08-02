from __future__ import annotations

import unittest

from app.backend.decision_center import (
    build_decision_center_response,
    find_decision,
)


class DecisionCenterNormalizerTests(unittest.TestCase):
    def test_normalizes_dashboard_snapshot(self):
        snapshot = {
            "generated_at": "2026-08-02T12:00:00+00:00",
            "ranking": {
                "portfolio_score": 72,
                "priority": {
                    "priority_type": "BUY",
                    "ticker": "AAA",
                    "reason": "Najlepsza okazja.",
                    "action": "Obserwuj poziom wejścia.",
                    "confidence": 84,
                },
                "insights": [
                    {
                        "ticker": "BBB",
                        "score": 35,
                        "confidence": 65,
                        "risk": "HIGH",
                        "buy_strength": 15,
                        "sell_strength": 82,
                        "warnings": ["Wysokie ryzyko."],
                    },
                    {
                        "ticker": "AAA",
                        "score": 88,
                        "confidence": 91,
                        "risk": "LOW",
                        "buy_strength": 90,
                        "sell_strength": 10,
                        "current_price": 100,
                        "fair_value": 120,
                        "reasons": ["Poniżej fair value."],
                    },
                ],
            },
            "action_recommendation": {
                "ticker": "AAA",
                "action": "KUP",
                "status": "READY",
                "suggested_quantity": 12,
                "estimated_cost": 1200.0,
                "entry_from": 95.0,
                "entry_to": 100.0,
                "max_entry": 100.0,
                "stop_loss": 90.0,
                "take_profit": 120.0,
                "buy_strength": 90,
                "confidence": 91,
                "risk": "LOW",
                "priority": 99,
                "reasons": ["Plan gotowy."],
                "warnings": [],
            },
            "recommendation": {
                "level": "BUY",
                "score": 81,
                "confidence": 87,
                "risk": "MEDIUM",
                "summary": "Najlepsza okazja: AAA.",
                "next_action": "Przygotuj pierwszą transzę.",
                "reasons": ["Dodatni margines bezpieczeństwa."],
                "warnings": [],
                "rule_impacts": [
                    {
                        "rule_name": "Cash",
                        "raw_score": -10,
                        "weight": 0.5,
                        "weighted_score": -5,
                    },
                    {
                        "rule_name": "Risk",
                        "raw_score": 5,
                        "weight": 0.8,
                        "weighted_score": 4,
                    },
                ],
            },
        }

        response = build_decision_center_response(snapshot)

        self.assertEqual(response["portfolio_score"], 72)
        self.assertEqual(response["summary"]["total"], 2)
        self.assertEqual(response["summary"]["buy"], 1)
        self.assertEqual(response["summary"]["sell"], 1)
        self.assertEqual(response["summary"]["high_risk"], 1)
        self.assertEqual(response["items"][0]["ticker"], "AAA")
        self.assertEqual(response["items"][0]["priority"], 1)
        self.assertAlmostEqual(
            response["items"][0]["margin_of_safety_pct"],
            20.0,
        )
        self.assertEqual(
            response["recommendation"]["level"],
            "BUY",
        )
        self.assertEqual(
            response["recommendation"]["readiness_score"],
            81,
        )
        self.assertNotIn(
            "score",
            response["recommendation"],
        )
        self.assertEqual(
            response["recommendation"]["rule_impacts"][0],
            {
                "rule_name": "Cash",
                "raw_score": -10,
                "weight": 0.5,
                "weighted_score": -5,
            },
        )
        self.assertEqual(
            response["action_plan"]["ticker"],
            "AAA",
        )
        self.assertEqual(
            response["action_plan"]["entry_from"],
            95.0,
        )
        self.assertEqual(
            response["action_plan"]["status"],
            "READY",
        )

    def test_prefers_prepared_decision_items(self):
        snapshot = {
            "decision_items": [
                {
                    "ticker": "PZU",
                    "name": "PZU SA",
                    "market": "GPW",
                    "recommendation": "BUY",
                    "score": 81,
                    "confidence": 80,
                    "risk": "LOW",
                    "priority": 1,
                    "current_price": 67.35,
                    "fair_value": 81.20,
                    "margin_of_safety_pct": 20.56,
                    "has_valuation": True,
                    "fair_value_source": "MANUAL",
                    "valuation_confidence": 75,
                    "valuation_rating": "ATTRACTIVE",
                    "valuation_created_at": "2026-08-02T10:00:00+00:00",
                    "buy_strength": 85,
                    "sell_strength": 15,
                    "explanation": "Kompletny model.",
                    "positive_factors": ["Trend wzrostowy."],
                    "negative_factors": [],
                    "next_action": "Obserwuj wejście.",
                }
            ],
            "decisions": [
                {
                    "ticker": "PZU",
                    "score": 81,
                    "current_price": 0,
                }
            ],
            "ranking": {
                "portfolio_score": 58,
                "insights": [],
            },
        }

        response = build_decision_center_response(snapshot)
        item = response["items"][0]

        self.assertEqual(item["current_price"], 67.35)
        self.assertEqual(item["fair_value"], 81.20)
        self.assertTrue(item["has_valuation"])
        self.assertEqual(item["fair_value_source"], "MANUAL")
        self.assertEqual(item["valuation_confidence"], 75)
        self.assertEqual(item["buy_strength"], 85)
        self.assertEqual(item["sell_strength"], 15)

    def test_supports_object_snapshots(self):
        class Insight:
            ticker = "XYZ"
            score = 55
            confidence = 60
            risk = "MEDIUM"
            buy_strength = 50
            sell_strength = 30
            reasons = ["Neutralna sytuacja."]

        class Ranking:
            portfolio_score = 55
            insights = [Insight()]
            priority = "Obserwuj portfel."

        class Snapshot:
            ranking = Ranking()
            recommendation = None

        response = build_decision_center_response(Snapshot())

        self.assertEqual(response["items"][0]["ticker"], "XYZ")
        self.assertEqual(response["items"][0]["recommendation"], "HOLD")
        self.assertEqual(response["priority"]["type"], "GENERAL")

    def test_find_decision_is_case_insensitive(self):
        response = {
            "items": [
                {"ticker": "PKO"},
                {"ticker": "DNP"},
            ]
        }

        self.assertEqual(
            find_decision(response, "pko"),
            {"ticker": "PKO"},
        )
        self.assertIsNone(find_decision(response, "ABC"))


    def test_missing_valuation_is_not_serialized_as_zero(self):
        response = build_decision_center_response(
            {
                "decision_items": [
                    {
                        "ticker": "PZU",
                        "score": 81,
                        "current_price": 71.08,
                        "fair_value": None,
                        "margin_of_safety_pct": None,
                        "has_valuation": False,
                        "fair_value_source": "",
                        "valuation_confidence": None,
                        "valuation_rating": "",
                        "valuation_created_at": "",
                    }
                ],
                "ranking": {
                    "portfolio_score": 58,
                },
            }
        )

        item = response["items"][0]
        self.assertFalse(item["has_valuation"])
        self.assertIsNone(item["fair_value"])
        self.assertIsNone(item["margin_of_safety_pct"])
