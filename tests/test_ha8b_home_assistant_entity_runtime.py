from __future__ import annotations

import json
from pathlib import Path
import py_compile
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "integrations" / "home_assistant" / "custom_components" / "inwestor"


class HA8bHomeAssistantEntityRuntimeTests(unittest.TestCase):
    def test_component_files_exist(self):
        expected = {
            "__init__.py",
            "const.py",
            "coordinator.py",
            "sensor.py",
            "config_flow.py",
            "manifest.json",
            "strings.json",
        }
        names = {p.name for p in COMPONENT.iterdir() if p.is_file()}
        self.assertTrue(expected.issubset(names))

    def test_manifest_contract(self):
        manifest = json.loads((COMPONENT / "manifest.json").read_text())
        self.assertEqual(manifest["domain"], "inwestor")
        self.assertTrue(manifest["config_flow"])
        self.assertEqual(manifest["iot_class"], "local_polling")
        self.assertEqual(manifest["requirements"], [])
        self.assertNotIn("documentation", manifest)
        self.assertNotIn("example.invalid", repr(manifest))

    def test_python_sources_compile_without_importing_home_assistant(self):
        for name in ("__init__.py", "const.py", "coordinator.py", "sensor.py", "config_flow.py"):
            py_compile.compile(str(COMPONENT / name), doraise=True)

    def test_runtime_reads_only_ha8a_entities_endpoint(self):
        const = (COMPONENT / "const.py").read_text()
        coordinator = (COMPONENT / "coordinator.py").read_text()

        self.assertIn('ENTITY_ENDPOINT = "/api/v1/home-assistant/entities"', const)
        self.assertIn('"Authorization": f"Bearer {self.api_token}"', coordinator)
        self.assertIn('session.get(', coordinator)
        self.assertNotIn('session.post(', coordinator)
        self.assertNotIn('session.put(', coordinator)
        self.assertNotIn('session.patch(', coordinator)
        self.assertNotIn('session.delete(', coordinator)

    def test_sensor_identity_is_based_on_ha8a_entity_key(self):
        source = (COMPONENT / "sensor.py").read_text()
        self.assertIn('self._attr_unique_id = f"inwestor:{entity_key}"', source)
        self.assertIn('self._attr_suggested_object_id = entity_key', source)
        self.assertIn('current = set(coordinator.data)', source)
        self.assertIn('new_keys = sorted(current - known)', source)

    def test_token_is_not_exposed_as_sensor_attribute(self):
        source = (COMPONENT / "sensor.py").read_text()
        self.assertNotIn("api_token", source)
        self.assertNotIn("Authorization", source)


if __name__ == "__main__":
    unittest.main()
