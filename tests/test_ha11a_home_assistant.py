from pathlib import Path
import json
import unittest

REPO = Path(__file__).resolve().parents[1]
CONST = REPO / "integrations/home_assistant/custom_components/inwestor/const.py"
COORD = REPO / "integrations/home_assistant/custom_components/inwestor/coordinator.py"
MANIFEST = REPO / "integrations/home_assistant/custom_components/inwestor/manifest.json"

class HA11aHomeAssistantTests(unittest.TestCase):
    def test_recent_reports_endpoint_constant(self):
        self.assertIn(
            'RECENT_REPORTS_ENDPOINT = "/api/v1/home-assistant/recent-reports"',
            CONST.read_text(encoding="utf-8"),
        )

    def test_existing_authenticated_reader_is_reused(self):
        text = COORD.read_text(encoding="utf-8")
        self.assertIn("def recent_reports_endpoint", text)
        self.assertIn("_recent_reports_entity(", text)
        self.assertIn('entities["inwestor_recent_reports"]', text)
        self.assertIn('f"{self.recent_reports_endpoint}?limit=10"', text)
        self.assertIn("recent_reports_payload = await self._read_json(", text)
        self.assertIn('"Authorization": f"Bearer {self.api_token}"', text)

    def test_safe_projection_uses_report_center_fields(self):
        text = COORD.read_text(encoding="utf-8")
        recent = text.split("def _recent_reports_entity", 1)[1].split(
            "def _event_title_and_message", 1
        )[0]
        for field in (
            "ticker", "company_name", "event_date", "published_at", "title", "url",
            "source", "score", "rating", "stars", "stars_text", "assessment",
            "coverage_pct", "max_score", "strengths", "weaknesses", "method",
        ):
            self.assertIn(f'"{field}"', recent)
        self.assertNotIn('"confidence_pct"', recent)
        self.assertIn('"entity_key": "inwestor_recent_reports"', recent)
        self.assertIn('"foundation": "HA11a"', recent)

    def test_manifest_version_at_least_038(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        version = tuple(int(part) for part in str(data.get("version") or "0.0.0").split("."))
        self.assertGreaterEqual(version, (0, 3, 8))

if __name__ == "__main__":
    unittest.main()
