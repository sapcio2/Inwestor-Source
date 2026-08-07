from pathlib import Path
import unittest


class BeneishMScoreStructureRC170h4bTests(unittest.TestCase):
    def test_classic_model_contract(self):
        module = Path("app/backend/beneish.py").read_text()
        self.assertIn("from app.backend.beneish_foundation import beneish_components", module)
        self.assertIn('INTERCEPT = -4.84', module)
        self.assertIn('MANIPULATION_THRESHOLD = -1.78', module)
        for token in (
            '"DSRI": 0.920', '"GMI": 0.528', '"AQI": 0.404',
            '"SGI": 0.892', '"DEPI": 0.115', '"SGAI": -0.172',
            '"LVGI": -0.327', '"TATA": 4.679',
        ):
            self.assertIn(token, module)


if __name__ == "__main__":
    unittest.main()
