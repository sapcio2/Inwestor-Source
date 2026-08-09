import unittest
from pathlib import Path

R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")

class T(unittest.TestCase):
    def test_guidance_helpers_exist(self):
        self.assertIn("function dailyActionCoverageGuidance(item)", JS)
        self.assertIn("function renderDailyActionCoverageGuidance(item)", JS)

    def test_none_guidance_exists(self):
        self.assertIn("SPRAWDŹ INSTRUMENT", JS)
        self.assertIn("Otwórz instrument i sprawdź szczegóły decyzji przed interpretacją rankingu.", JS)

    def test_partial_guidance_exists(self):
        self.assertIn("ZWERYFIKUJ HISTORIĘ", JS)
        self.assertIn("Historia jest częściowa. Zweryfikuj starsze wpisy i świeżość danych.", JS)

    def test_guidance_is_rendered_for_missing_and_partial(self):
        self.assertIn("renderDailyActionCoverageGuidance(gaps.none[0])", JS)
        self.assertIn("renderDailyActionCoverageGuidance(gaps.partial[0])", JS)

    def test_guidance_styles_exist(self):
        self.assertIn(".daily-action-missing-coverage__guidance {", CSS)

if __name__=="__main__":
    unittest.main()
