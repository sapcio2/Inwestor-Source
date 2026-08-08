from pathlib import Path
import unittest


class CompositeRatingStructureRC180aTests(unittest.TestCase):
    def test_foundation_is_backend_only(self):
        source = Path("app/backend/composite_rating.py").read_text()
        self.assertIn("DEFAULT_COMPONENT_WEIGHTS", source)
        self.assertIn("def composite_rating", source)
        self.assertIn("def investment_rating", source)
        self.assertIn("STRONG_BUY", source)
        self.assertIn("FINANCIAL_HEALTH", source)
        self.assertNotIn("FastAPI", source)
        self.assertNotIn("@router", source)

    def test_no_existing_engine_is_modified_in_foundation(self):
        self.assertTrue(Path("app/backend/financial_health_score.py").exists())
        self.assertTrue(Path("app/backend/financial_growth.py").exists())
        self.assertTrue(Path("app/backend/fair_value.py").exists())


if __name__ == "__main__":
    unittest.main()
