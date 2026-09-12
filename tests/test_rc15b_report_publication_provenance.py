import unittest
from pathlib import Path
from app.services.gpw_report_publication import _extract_published_at

class ReportPublicationProvenanceTests(unittest.TestCase):
    def test_bankier_iso_publication_time_is_supported(self):
        html = "<html><body><div>2026-09-09 17:21</div></body></html>"
        result = _extract_published_at(lambda url: html, "https://example.invalid/report", "2026-09-09")
        self.assertEqual(result, "2026-09-09T17:21:00")

    def test_frontend_preserves_publication_provenance(self):
        js = Path("app/frontend/report_center.js").read_text(encoding="utf-8")
        self.assertIn("publication_source: String(item.publication_source ||", js)
        self.assertIn("publication_url: String(item.publication_url ||", js)
        self.assertIn("published_at: String(item.published_at ||", js)
        self.assertIn("renderPublication(item)", js)
        self.assertIn("Publikacja raportu", js)
        self.assertIn("Bankier / ESPI", js)
        self.assertIn("Źródło danych finansowych", js)

if __name__ == "__main__":
    unittest.main()
