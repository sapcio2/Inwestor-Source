from pathlib import Path
import unittest

class CompositeRatingRestStructureRC180dTests(unittest.TestCase):
    def test_rest_layer_is_connected_without_frontend_changes(self):
        internal = Path("app/api/internal.py").read_text()
        deps = Path("app/backend/dependencies.py").read_text()
        routes = Path("app/backend/routes/market_intelligence.py").read_text()
        schemas = Path("app/backend/schemas.py").read_text()

        self.assertIn("market_intelligence_composite_rating", internal)
        self.assertIn("market_intelligence_composite_rating", deps)
        self.assertIn('"/composite-rating/{market}/{ticker}"', routes)
        self.assertIn("CompositeRatingResponse", schemas)

if __name__ == "__main__":
    unittest.main()
