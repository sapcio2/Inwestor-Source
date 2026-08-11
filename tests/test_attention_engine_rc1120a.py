import unittest
from app.backend.attention_engine import build_attention_brief

class AttentionEngineRC1120aTests(unittest.TestCase):
    def test_empty_sources_return_ok(self):
        result = build_attention_brief({"items": [], "portfolio_health": None}, {"items": []})
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["attention_count"], 0)
        self.assertFalse(result["automatic_trading"])

    def test_high_portfolio_alert_is_visible(self):
        dc = {
            "items": [{"ticker": "PZU", "market": "GPW"}],
            "portfolio_health": {
                "alerts": [{
                    "code": "X",
                    "severity": "HIGH",
                    "title": "Koncentracja",
                    "message": "Pozycja jest zbyt duża.",
                    "ticker": "PZU",
                }],
                "recommendations": [],
            },
        }
        result = build_attention_brief(dc, {"items": []})
        self.assertEqual(result["items"][0]["ticker"], "PZU")
        self.assertEqual(result["items"][0]["category"], "PORTFOLIO")

    def test_analyze_now_without_real_trigger_is_quiet(self):
        queue = {"items": [{
            "market": "GPW",
            "ticker": "GPP",
            "queue_action": "ANALYZE_NOW",
            "decision_ready": True,
            "data_quality_status": "HIGH",
            "data_quality_reason": "",
            "reason": "Wysoki score.",
        }]}
        result = build_attention_brief(
            {
                "portfolio_health": None,
                "items": [{
                    "ticker": "GPP",
                    "recommendation": "HOLD",
                    "risk": "LOW",
                }],
            },
            queue,
        )
        self.assertEqual(result["attention_count"], 0)
        self.assertEqual(result["quiet_count"], 1)

    def test_near_event_is_visible(self):
        dc = {"portfolio_health": None, "items": [{
            "market": "GPW",
            "ticker": "DNP",
            "recommendation": "HOLD",
            "risk": "LOW",
            "event_days": 2,
            "event_type": "RAPORT",
            "event_context": "RAPORT za 2 dni",
        }]}
        result = build_attention_brief(dc, {"items": []})
        self.assertEqual(result["items"][0]["category"], "EVENT")

    def test_quiet_count(self):
        dc = {"portfolio_health": None, "items": [
            {"ticker": "AAA", "recommendation": "HOLD", "risk": "LOW"},
            {"ticker": "BBB", "recommendation": "SELL", "risk": "MEDIUM"},
            {"ticker": "CCC", "recommendation": "HOLD", "risk": "LOW"},
        ]}
        result = build_attention_brief(dc, {"items": []})
        self.assertEqual(result["checked_count"], 3)
        self.assertEqual(result["quiet_count"], 2)

if __name__ == "__main__":
    unittest.main()
