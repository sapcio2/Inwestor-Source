from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
COORD = ROOT / "integrations/home_assistant/custom_components/inwestor/coordinator.py"
CONST = ROOT / "integrations/home_assistant/custom_components/inwestor/const.py"
MANIFEST = ROOT / "integrations/home_assistant/custom_components/inwestor/manifest.json"
CARD = ROOT / "integrations/home_assistant/lovelace/inwestor_system_dashboard_card.yaml"


class HA13aSystemDashboardTests(unittest.TestCase):
    def test_manifest_version(self):
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(data["version"], "0.3.13")

    def test_system_endpoint_constant_and_existing_projection(self):
        const = CONST.read_text(encoding="utf-8")
        coord = COORD.read_text(encoding="utf-8")
        self.assertIn('SYSTEM_ALERTS_ENDPOINT = "/api/v1/home-assistant/system-alerts"', const)
        self.assertIn('"entity_key": "inwestor_system_status"', coord)
        self.assertIn('entities["inwestor_system_status"] = _system_dashboard_entity(system_payload)', coord)
        self.assertNotIn("inwestor_system_dashboard", coord)

    def test_projection_contains_dashboard_fields(self):
        coord = COORD.read_text(encoding="utf-8")
        for token in (
            '"alert_count"', '"alerts"', '"backend"', '"database"',
            '"schema_version"', '"full_update"', '"gpw"', '"usa"',
        ):
            self.assertIn(token, coord)

    def test_lovelace_uses_existing_system_sensor(self):
        card = CARD.read_text(encoding="utf-8")
        self.assertIn("sensor.inwestor_5_0_inwestor_stan_systemu", card)
        self.assertNotIn("inwestor_system_dashboard", card)
        self.assertIn("full_update", card)
        self.assertIn("gpw", card)
        self.assertIn("usa", card)


if __name__ == "__main__":
    unittest.main()
