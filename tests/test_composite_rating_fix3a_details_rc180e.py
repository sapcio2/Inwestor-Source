from pathlib import Path
import unittest


class CompositeRatingFix3aDetailsRC180eTests(unittest.TestCase):
    def test_component_details_expose_weights_contribution_confidence_and_source(self):
        js = Path("app/frontend/composite_rating.js").read_text()
        for token in (
            "Waga modelu",
            "Waga efektywna",
            "Wkład",
            "Pewność",
            "Źródło:",
            "configured_weight",
            "effective_weight",
            "weighted_contribution",
        ):
            self.assertIn(token, js)

    def test_diagnostics_for_missing_sources_is_present(self):
        js = Path("app/frontend/composite_rating.js").read_text()

        # FIX3b replaced the original single diagnostics heading with two
        # clearer sections: user-facing missing-data diagnostics and
        # a separate technical-errors section.
        self.assertIn("Dlaczego brakuje danych?", js)
        self.assertIn("Błędy techniczne źródeł", js)
        self.assertIn("data.diagnostics", js)
        self.assertIn("data.errors", js)


if __name__ == "__main__":
    unittest.main()
