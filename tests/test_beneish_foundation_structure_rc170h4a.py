from pathlib import Path
import unittest


class BeneishFoundationStructureRC170h4aTests(unittest.TestCase):
    def test_stage_contains_components_but_not_final_m_score(self):
        module = Path("app/backend/beneish_foundation.py").read_text()
        for code in ("DSRI", "GMI", "AQI", "SGI", "DEPI", "SGAI", "LVGI", "TATA"):
            self.assertIn(f'"{code}"', module)
        self.assertNotIn("def beneish_m_score", module)
        self.assertNotIn("m_score =", module)

    def test_foundation_reuses_financial_health_pair(self):
        module = Path("app/backend/beneish_foundation.py").read_text()
        self.assertIn(
            "from app.backend.financial_health import load_statement_pair",
            module,
        )


if __name__ == "__main__":
    unittest.main()
