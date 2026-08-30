from __future__ import annotations

import unittest

from app.backend.application import create_app


class HA7bPositionsContractTests(unittest.TestCase):
    def test_openapi_exposes_positions_endpoint(self):
        app = create_app()
        schema = app.openapi()
        path = schema["paths"]["/api/v1/home-assistant/positions"]["get"]
        self.assertEqual(path["operationId"], "home_assistant.positions")

    def test_positions_response_schema_is_controlled(self):
        app = create_app()
        schema = app.openapi()
        schemas = schema["components"]["schemas"]
        props = schemas["HomeAssistantPositionItem"]["properties"]

        self.assertIn("ticker", props)
        self.assertIn("market", props)
        self.assertIn("current_price", props)
        self.assertIn("value_pln", props)
        self.assertIn("return_pct", props)

        forbidden = {
            "account_number",
            "account_type",
            "transactions",
            "orders",
            "realized_result",
        }
        self.assertTrue(forbidden.isdisjoint(props))


if __name__ == "__main__":
    unittest.main()
