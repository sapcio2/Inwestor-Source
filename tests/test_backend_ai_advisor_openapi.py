from __future__ import annotations

import unittest

from app.backend.application import create_app
from app.backend.config import BackendSettings


class DummyAPI:
    def close(self):
        pass


class BackendAIAdvisorOpenAPITests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=DummyAPI,
            initialize_runtime=False,
        )

    def test_openapi_contract(self):
        schema = self.app.openapi()
        operation = schema["paths"][
            "/api/v1/ai-advisor"
        ]["get"]

        self.assertEqual(
            operation["operationId"],
            "ai_advisor.report",
        )
        self.assertEqual(
            operation["responses"]["200"]["content"][
                "application/json"
            ]["schema"]["$ref"],
            "#/components/schemas/AIAdvisorResponse",
        )

    def test_endpoint_has_ai_advisor_tag(self):
        schema = self.app.openapi()
        operation = schema["paths"][
            "/api/v1/ai-advisor"
        ]["get"]

        self.assertIn("AI Advisor", operation["tags"])


if __name__ == "__main__":
    unittest.main()
