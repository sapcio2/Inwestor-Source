from __future__ import annotations

import unittest
from app.backend.application import create_app


class AutomationBackendContractRC1130aTests(unittest.TestCase):
    def test_openapi_exposes_automation_foundation(self):
        schema = create_app(initialize_runtime=False).openapi()
        expected = {
            "/api/v1/automation/status": "get",
            "/api/v1/automation/settings": "get",
            "/api/v1/automation/runs": "get",
            "/api/v1/automation/runs/{run_id}": "get",
            "/api/v1/automation/full-update": "post",
        }
        for path, method in expected.items():
            self.assertIn(path, schema["paths"])
            self.assertIn(method, schema["paths"][path])
            self.assertEqual(schema["paths"][path][method]["tags"], ["Automation"])


if __name__ == "__main__":
    unittest.main()
