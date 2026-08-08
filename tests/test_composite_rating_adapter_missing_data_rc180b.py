import unittest
from app.backend.composite_rating_adapters import (
    composite_rating_from_engines,
    valuation_component,
    financial_health_component,
    growth_component,
    quality_component,
)


class CompositeRatingAdapterMissingDataRC180bTests(unittest.TestCase):
    def test_empty_payloads_return_none_components(self):
        self.assertIsNone(valuation_component(None))
        self.assertIsNone(financial_health_component({}))
        self.assertIsNone(growth_component({}))
        self.assertIsNone(quality_component())

    def test_partial_engine_data_keeps_coverage_semantics(self):
        result = composite_rating_from_engines(
            valuation={"score": 80},
            financial_health={"score": 70},
        )
        self.assertEqual(result["coverage_pct"], 60.0)
        self.assertEqual(result["available_components"], 2)
        self.assertFalse(result["complete"])


if __name__ == "__main__":
    unittest.main()
