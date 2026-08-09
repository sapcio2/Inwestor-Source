import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
APP=(R/"app/frontend/app.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_helpers_exist(self):
        self.assertIn("function readinessFocusGuidanceForTarget(target)", APP)
        self.assertIn("function attachReadinessFocusGuidance(target)", APP)

    def test_none_guidance_exists(self):
        self.assertIn('label: "BRAK HISTORII"', APP)
        self.assertIn("Otwórz instrument i sprawdź szczegóły decyzji", APP)

    def test_partial_guidance_exists(self):
        self.assertIn('label: "CZĘŚCIOWA HISTORIA"', APP)
        self.assertIn("Zweryfikuj starsze wpisy i świeżość danych", APP)

    def test_low_trust_guidance_exists(self):
        self.assertIn('label: "NISKI TRUST"', APP)
        self.assertIn("Potraktuj ranking ostrożnie", APP)

    def test_focus_attaches_guidance(self):
        self.assertIn("attachReadinessFocusGuidance(target);", APP)

    def test_styles_exist(self):
        self.assertIn(".daily-action-readiness-focus-guidance {", CSS)
        self.assertIn('[data-readiness-focus-guidance="LOW_TRUST"]', CSS)

if __name__=="__main__":
    unittest.main()
