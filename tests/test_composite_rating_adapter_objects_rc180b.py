from dataclasses import dataclass
import unittest
from app.backend.composite_rating_adapters import (
    valuation_component,
    financial_health_component,
)


@dataclass
class FairValueFixture:
    fair_value: float
    market_price: float
    source: str = "DCF"


@dataclass
class HealthFixture:
    score: float
    confidence_pct: float


class CompositeRatingAdapterObjectsRC180bTests(unittest.TestCase):
    def test_dataclass_valuation_is_supported(self):
        result = valuation_component(FairValueFixture(125, 100))
        self.assertEqual(result["score"], 75.0)
        self.assertEqual(result["source"], "DCF")

    def test_dataclass_financial_health_is_supported(self):
        result = financial_health_component(HealthFixture(77, 88))
        self.assertEqual(result["score"], 77.0)
        self.assertEqual(result["confidence_pct"], 88)


if __name__ == "__main__":
    unittest.main()
