import unittest

from app.intelligence.rule_weight_engine import RuleWeightEngine


class RuleWeightEngineTests(unittest.TestCase):
    def test_applies_default_weights(self):
        engine = RuleWeightEngine()
        expected = {
            "Cash": (-10, -5),
            "Risk": (5, 4),
            "Events": (-20, -8),
            "Orders": (-3, -2),
            "Decisions": (-30, -15),
        }
        for name, (raw, weighted) in expected.items():
            with self.subTest(name=name):
                self.assertEqual(
                    engine.apply(name, raw).weighted_score,
                    weighted,
                )

    def test_unknown_rule_keeps_full_impact(self):
        impact = RuleWeightEngine().apply("Custom", 7)
        self.assertEqual(impact.weight, 1.0)
        self.assertEqual(impact.weighted_score, 7)

    def test_rejects_invalid_weights(self):
        with self.assertRaises(ValueError):
            RuleWeightEngine({"Cash": -0.1})
        with self.assertRaises(ValueError):
            RuleWeightEngine({"Cash": 2.1})


if __name__ == "__main__":
    unittest.main()
