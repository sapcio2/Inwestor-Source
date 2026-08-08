import unittest
from app.backend.composite_decision_details import build_composite_decision_details


def composite(health=70, coverage=100, confidence=90):
    return {"market":"GPW","ticker":"TEST","score":72,"rating":"GOOD","coverage_pct":coverage,"confidence_pct":confidence,"available_components":4,"total_components":4,"components":[
        {"name":"VALUATION","normalized_score":75,"confidence_pct":90,"available":True},
        {"name":"FINANCIAL_HEALTH","normalized_score":health,"confidence_pct":90,"available":True},
        {"name":"GROWTH","normalized_score":65,"confidence_pct":90,"available":True},
        {"name":"QUALITY","normalized_score":68,"confidence_pct":90,"available":True},
    ],"diagnostics":[]}

class DecisionExplainabilityRC180STests(unittest.TestCase):
    def test_exposes_human_readable_explanation(self):
        r=build_composite_decision_details(composite(), priority_action="TOP_PICK", priority_reason="Dobry profil.", queue_action="ANALYZE_NOW")
        self.assertEqual(r["priority_label"],"TOP PICK")
        self.assertEqual(r["queue_label"],"ANALIZUJ TERAZ")
        for key in ("decision_summary","decision_reason","risk_summary","next_step"):
            self.assertTrue(r[key])
        self.assertEqual(r["decision_reason"], r["priority_reason"])

    def test_guard_reason_becomes_final_decision_reason(self):
        r=build_composite_decision_details(composite(health=20), priority_action="TOP_PICK", priority_reason="Stary powód TOP PICK.", queue_action="ANALYZE_NOW")
        self.assertEqual(r["priority_action"],"AVOID")
        self.assertEqual(r["priority_label"],"UNIKAJ")
        self.assertEqual(r["queue_action"],"SKIP")
        self.assertEqual(r["queue_label"],"POMIŃ")
        self.assertNotEqual(r["decision_reason"],"Stary powód TOP PICK.")
        self.assertIn("Krytycznie",r["decision_reason"])
        self.assertEqual(r["decision_reason"],r["priority_reason"])

    def test_insufficient_data_explains_wait(self):
        r=build_composite_decision_details(composite(coverage=20, confidence=20), priority_action="TOP_PICK", priority_reason="Raw.", queue_action="ANALYZE_NOW")
        self.assertEqual(r["priority_action"],"WAIT")
        self.assertEqual(r["queue_action"],"MONITOR")
        self.assertEqual(r["priority_label"],"POCZEKAJ")
        self.assertTrue(r["next_step"])

if __name__ == '__main__': unittest.main()
