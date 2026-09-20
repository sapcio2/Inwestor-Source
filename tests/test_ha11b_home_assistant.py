from pathlib import Path
import json, unittest
REPO=Path(__file__).resolve().parents[1]
BACKEND=REPO/"app/backend/routes/home_assistant.py"
CONST=REPO/"integrations/home_assistant/custom_components/inwestor/const.py"
COORD=REPO/"integrations/home_assistant/custom_components/inwestor/coordinator.py"
MANIFEST=REPO/"integrations/home_assistant/custom_components/inwestor/manifest.json"

class HA11bHomeAssistantContractTests(unittest.TestCase):

    def test_upcoming_reports_request_is_awaited_and_uses_base_url(self):
        from pathlib import Path
        source = Path(
            "integrations/home_assistant/custom_components/inwestor/coordinator.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'return f"{self.base_url}{UPCOMING_REPORTS_ENDPOINT}"',
            source,
        )
        self.assertIn(
            'upcoming_reports_payload = await self._read_json(',
            source,
        )
        self.assertNotIn(
            'upcoming_reports_payload = self._read_json(',
            source,
        )

    @classmethod
    def setUpClass(cls):
        cls.backend=BACKEND.read_text(encoding="utf-8")
        cls.const=CONST.read_text(encoding="utf-8")
        cls.coord=COORD.read_text(encoding="utf-8")
        cls.manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    def test_endpoint_and_report_center_reuse(self):
        self.assertIn('"/upcoming-reports"',self.backend)
        self.assertNotIn('"/home-assistant/upcoming-reports"',self.backend)
        self.assertIn("build_report_center",self.backend)
        self.assertIn('"foundation":"HA11b"',self.backend)
        self.assertIn('"read_only":True',self.backend)
    def test_runtime_router_has_single_home_assistant_prefix(self):
        from app.backend.routes.home_assistant import router
        paths = {getattr(route, 'path', '') for route in router.routes}
        self.assertIn('/api/v1/home-assistant/upcoming-reports', paths)
        self.assertNotIn('/api/v1/home-assistant/home-assistant/upcoming-reports', paths)

    def test_integration_endpoint_and_entity(self):
        self.assertIn('UPCOMING_REPORTS_ENDPOINT = "/api/v1/home-assistant/upcoming-reports"',self.const)
        self.assertIn("def upcoming_reports_endpoint",self.coord)
        self.assertIn("def _upcoming_reports_entity",self.coord)
        self.assertIn('entities["inwestor_upcoming_reports"]',self.coord)
        self.assertIn('f"{self.upcoming_reports_endpoint}?days=7"', self.coord)
        self.assertIn("upcoming_reports_payload = await self._read_json(", self.coord)
    def test_safe_projection(self):
        section=self.coord.split("def _upcoming_reports_entity",1)[1].split("def _recent_reports_entity",1)[0]
        for field in ("ticker","company_name","event_date","days_until","status","source","in_portfolio","in_watchlist","mine"):
            self.assertIn(f'"{field}"',section)
        self.assertIn('"entity_key": "inwestor_upcoming_reports"',section)
        self.assertIn('"foundation": "HA11b"',section)
    def test_manifest_version(self):
        self.assertGreaterEqual(tuple(map(int, self.manifest.get("version", "0.0.0").split("."))), (0, 3, 9))

if __name__=="__main__":
    unittest.main()
