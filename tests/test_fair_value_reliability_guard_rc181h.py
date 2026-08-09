import unittest
from app.backend.fair_value import _apply_fair_value_reliability_guard_rc181h

class T(unittest.TestCase):
    def test_downside_guard(self):
        models=[
            {"model":"EARNINGS_MULTIPLE","fair_value":35.0,"weight":35,"details":""},
            {"model":"BOOK_VALUE","fair_value":16.0,"weight":20,"details":""},
            {"model":"EV_EBITDA","fair_value":31.0,"weight":25,"details":""},
            {"model":"FCF_YIELD","fair_value":53.0,"weight":20,"details":""},
        ]
        guarded,warnings,meta=_apply_fair_value_reliability_guard_rc181h(models,[],53.0)
        vals={m["model"]:m["fair_value"] for m in guarded}
        self.assertGreaterEqual(vals["EARNINGS_MULTIPLE"],42.4)
        self.assertGreaterEqual(vals["BOOK_VALUE"],42.4)
        self.assertGreaterEqual(vals["EV_EBITDA"],42.4)
        self.assertGreater(meta["confidence_penalty"],0)
        self.assertTrue(any("[RELIABILITY]" in x for x in warnings))

    def test_upside_and_weak_dcf_guard(self):
        models=[
            {"model":"EARNINGS_MULTIPLE","fair_value":12.78,"weight":35,"details":""},
            {"model":"BOOK_VALUE","fair_value":14.17,"weight":20,"details":""},
            {"model":"EV_EBITDA","fair_value":10.09,"weight":25,"details":""},
            {"model":"FCF_YIELD","fair_value":16.55,"weight":20,"details":""},
            {"model":"DCF","fair_value":17.70,"weight":35,"details":""},
            {"model":"COMPARABLES","fair_value":25.67,"weight":30,"details":""},
        ]
        guarded,_,meta=_apply_fair_value_reliability_guard_rc181h(
            models,
            ["Brak wystarczającej historii FCF; zastosowano jawne założenie wzrostu 3,0%."],
            6.15,
        )
        d={m["model"]:m for m in guarded}
        self.assertLessEqual(d["EARNINGS_MULTIPLE"]["fair_value"],9.84)
        self.assertLessEqual(d["DCF"]["fair_value"],9.23)
        self.assertLessEqual(d["COMPARABLES"]["fair_value"],11.07)
        self.assertLess(d["DCF"]["weight"],35)
        self.assertLess(d["COMPARABLES"]["weight"],30)
        self.assertGreaterEqual(meta["confidence_penalty"],20)

    def test_reasonable_values_unchanged(self):
        models=[
            {"model":"EARNINGS_MULTIPLE","fair_value":54.0,"weight":35,"details":""},
            {"model":"FCF_YIELD","fair_value":58.0,"weight":20,"details":""},
        ]
        guarded,_,meta=_apply_fair_value_reliability_guard_rc181h(models,[],53.0)
        self.assertEqual([m["fair_value"] for m in guarded],[54.0,58.0])
        self.assertEqual(meta["confidence_penalty"],0)
