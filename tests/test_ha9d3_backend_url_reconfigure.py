from __future__ import annotations

import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FLOW = ROOT / "integrations/home_assistant/custom_components/inwestor/config_flow.py"
MANIFEST = ROOT / "integrations/home_assistant/custom_components/inwestor/manifest.json"

class HA9d3BackendURLReconfigureTests(unittest.TestCase):
    def test_reconfigure_step_exists_and_source_compiles(self):
        text = FLOW.read_text()
        ast.parse(text)
        self.assertIn("async def async_step_reconfigure(", text)
        self.assertIn("entry = self._get_reconfigure_entry()", text)

    def test_reconfigure_preserves_token_and_entry_identity(self):
        text = FLOW.read_text()
        method = text.split("async def async_step_reconfigure(", 1)[1]
        self.assertIn("token = str(entry.data[CONF_API_TOKEN]).strip()", method)
        self.assertIn("data_updates={CONF_BASE_URL: base_url}", method)
        self.assertNotIn("async_create_entry(", method)
        self.assertNotIn("CONF_API_TOKEN: token", method)

    def test_reconfigure_validates_new_backend_before_update(self):
        text = FLOW.read_text()
        method = text.split("async def async_step_reconfigure(", 1)[1]
        self.assertIn("await _validate(self.hass, base_url, token)", method)
        self.assertIn('"cannot_connect"', method)
        self.assertIn('"invalid_auth"', method)
        self.assertIn('"invalid_response"', method)

    def test_reconfigure_prefills_current_url(self):
        text = FLOW.read_text()
        method = text.split("async def async_step_reconfigure(", 1)[1]
        self.assertIn('default=str(entry.data.get(CONF_BASE_URL, ""))', method)
        self.assertIn('step_id="reconfigure"', method)

    def test_manifest_version(self):
        manifest = json.loads(MANIFEST.read_text())
        version = tuple(int(part) for part in str(manifest["version"]).split("."))
        self.assertGreaterEqual(version, (0, 3, 3))

if __name__ == "__main__":
    unittest.main()
