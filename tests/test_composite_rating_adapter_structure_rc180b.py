from pathlib import Path
import unittest


class CompositeRatingAdapterStructureRC180bTests(unittest.TestCase):
    def test_adapter_layer_is_isolated_from_rest_and_ui(self):
        source = Path("app/backend/composite_rating_adapters.py").read_text()
        self.assertIn("def composite_rating_from_engines", source)
        self.assertIn("def valuation_component", source)
        self.assertIn("def financial_health_component", source)
        self.assertIn("def growth_component", source)
        self.assertIn("def quality_component", source)
        self.assertNotIn("FastAPI", source)
        self.assertNotIn("@router", source)
        self.assertNotIn("fetch(", source)


if __name__ == "__main__":
    unittest.main()
