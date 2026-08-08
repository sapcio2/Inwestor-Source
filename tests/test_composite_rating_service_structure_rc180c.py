from pathlib import Path
import unittest


class CompositeRatingServiceStructureRC180cTests(unittest.TestCase):
    def test_service_is_backend_only_and_read_only(self):
        source = Path("app/backend/composite_rating_service.py").read_text()
        self.assertIn("def composite_rating_service", source)
        self.assertIn("financial_health_score", source)
        self.assertIn("growth_summary", source)
        self.assertIn("piotroski_f_score", source)
        self.assertIn("altman_z_score", source)
        self.assertIn("beneish_m_score", source)
        self.assertNotIn("@router", source)
        self.assertNotIn("FastAPI", source)
        self.assertNotIn("INSERT INTO", source)
        self.assertNotIn("UPDATE ", source)


if __name__ == "__main__":
    unittest.main()
