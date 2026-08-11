import unittest
from app.backend.attention_engine import build_attention_brief

class AttentionEngineV2RC1120bTests(unittest.TestCase):
    def test_plain_analyze_now_is_not_attention(self):
        dc = {
            "portfolio_health": None,
            "items": [{"market":"GPW","ticker":"ACP","recommendation":"HOLD","risk":"LOW"}],
        }
        queue = {"items":[{
            "market":"GPW","ticker":"ACP","queue_action":"ANALYZE_NOW",
            "decision_ready":True,"data_quality_status":"HIGH",
            "data_quality_reason":"","reason":"Wysoki score."
        }]}
        result = build_attention_brief(dc, queue)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["attention_count"], 0)
        self.assertEqual(result["quiet_count"], 1)

    def test_multiple_plain_analyze_now_do_not_fill_top_five(self):
        tickers = ["ACP","AMB","CMCSA","DCR"]
        dc = {
            "portfolio_health": None,
            "items": [{"market":"GPW","ticker":t,"recommendation":"HOLD","risk":"LOW"} for t in tickers],
        }
        queue = {"items":[{
            "market":"GPW","ticker":t,"queue_action":"ANALYZE_NOW",
            "decision_ready":True,"data_quality_status":"HIGH",
            "data_quality_reason":"","reason":"Wysoki score."
        } for t in tickers]}
        result = build_attention_brief(dc, queue)
        self.assertEqual(result["attention_count"], 0)
        self.assertEqual(result["checked_count"], 4)
        self.assertEqual(result["quiet_count"], 4)

    def test_review_with_data_problem_is_attention(self):
        dc = {
            "portfolio_health": None,
            "items": [{"market":"GPW","ticker":"GPP","recommendation":"HOLD","risk":"LOW"}],
        }
        queue = {"items":[{
            "market":"GPW","ticker":"GPP","queue_action":"REVIEW",
            "decision_ready":False,"data_quality_status":"INSUFFICIENT",
            "data_quality_reason":"Brakuje aktualnych danych finansowych.",
            "reason":"Review."
        }]}
        result = build_attention_brief(dc, queue)
        self.assertEqual(result["attention_count"], 1)
        self.assertEqual(result["items"][0]["category"], "DATA")
        self.assertEqual(result["items"][0]["severity"], "WARNING")

    def test_review_without_real_trigger_is_ignored(self):
        dc = {
            "portfolio_health": None,
            "items": [{"market":"GPW","ticker":"XYZ","recommendation":"HOLD","risk":"LOW"}],
        }
        queue = {"items":[{
            "market":"GPW","ticker":"XYZ","queue_action":"REVIEW",
            "decision_ready":True,"data_quality_status":"HIGH",
            "data_quality_reason":"","reason":"Standardowy review."
        }]}
        result = build_attention_brief(dc, queue)
        self.assertEqual(result["attention_count"], 0)

    def test_real_portfolio_alert_still_wins(self):
        dc = {
            "items": [{"ticker":"PZU","market":"GPW"}],
            "portfolio_health": {
                "alerts": [{
                    "code":"LOW_CASH","severity":"HIGH",
                    "title":"Odbuduj bufor gotówkowy",
                    "message":"Wolna gotówka poniżej ustalonego progu.",
                    "ticker":""
                }],
                "recommendations": [],
            },
        }
        queue = {"items":[{
            "market":"GPW","ticker":"ACP","queue_action":"ANALYZE_NOW",
            "decision_ready":True,"data_quality_status":"HIGH",
            "data_quality_reason":"","reason":"Wysoki score."
        }]}
        result = build_attention_brief(dc, queue)
        self.assertEqual(result["attention_count"], 1)
        self.assertEqual(result["items"][0]["category"], "PORTFOLIO")

if __name__ == "__main__":
    unittest.main()
