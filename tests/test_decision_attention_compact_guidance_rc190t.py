import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS = (ROOT / "app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_helper_exists(self):
        self.assertIn("function decisionAttentionCompactGuidance(signal)", JS)

    def test_warning_guidance_exists(self):
        self.assertIn('signal?.level === "WARNING"', JS)
        self.assertIn("Przejrzyj przyczyny alertu i świeżość danych", JS)

    def test_watch_guidance_exists(self):
        self.assertIn('signal?.level === "WATCH"', JS)
        self.assertIn("kolejnym odświeżeniu lub rechecku", JS)

    def test_info_guidance_exists(self):
        self.assertIn("Brak pilnej akcji. Kontynuuj standardowy monitoring decyzji.", JS)

    def test_guidance_is_rendered(self):
        self.assertIn("const guidance = decisionAttentionCompactGuidance(signal);", JS)
        self.assertIn('decision-attention-compact__guidance', JS)
        self.assertIn("${guidance.label}", JS)
        self.assertIn("${guidance.action}", JS)

    def test_styles_exist(self):
        self.assertIn(".decision-attention-compact__guidance {", CSS)

if __name__ == "__main__":
    unittest.main()
