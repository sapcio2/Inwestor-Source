from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_contract(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        css=Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for token in ("Kalibracja","Reliability Guard","DCF","Comparables","Confidence FV"):
            self.assertIn(token,js)
        self.assertIn("RC1.8.1j FIX1 layout cleanup",css)
