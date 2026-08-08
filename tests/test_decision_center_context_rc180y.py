import unittest
from app.backend.decision_center import _normalize_item

class T(unittest.TestCase):
    def test_event_context(self):
        n=_normalize_item({"ticker":"ABC","recommendation":"HOLD","score":70,"event_days":14,"event_type":"Raport"},1)
        self.assertEqual(n["event_context"],"Raport za 14 dni")

    def test_no_event_context(self):
        n=_normalize_item({"ticker":"ABC","recommendation":"HOLD","score":70},1)
        self.assertIsNone(n["event_days"])
        self.assertEqual(n["event_context"],"")

    def test_reason_not_sell_signal(self):
        n=_normalize_item({"ticker":"ABC","recommendation":"HOLD","score":70,"weight_pct":16,"max_position_pct":12},1)
        self.assertIn("samo w sobie nie jest sygnałem sprzedaży",n["portfolio_constraint_reason"])

if __name__=="__main__":
    unittest.main()
