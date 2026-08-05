from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
class ScannerWebFoundationTests(unittest.TestCase):
    def test_frontend_view_and_module(self):
        html=(ROOT/'app/frontend/index.html').read_text()
        js=(ROOT/'app/frontend/scanner.js').read_text()
        app=(ROOT/'app/frontend/app.js').read_text()
        self.assertIn('id="scanner-view"', html)
        self.assertIn('Uruchom skaner', html)
        self.assertIn('class ScannerView', js)
        self.assertIn('scannerView.load()', app)
    def test_styles(self):
        css=(ROOT/'app/frontend/styles.css').read_text()
        self.assertIn('.scanner-controls', css)
        self.assertIn('@media(max-width:800px)', css)
