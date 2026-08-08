from pathlib import Path
import unittest

class CompositeRatingWebRendererRC180eTests(unittest.TestCase):
    def test_renderer_exposes_score_rating_coverage_and_dynamic_components(self):
        js=Path("app/frontend/composite_rating.js").read_text()
        for token in [
            "Composite Investment Score",
            "coverage_pct",
            "confidence_pct",
            "available_components",
            "normalized_score",
            "components.map",
            "item.name",
            "item.available",
        ]:
            self.assertIn(token,js)

if __name__=="__main__":
    unittest.main()
