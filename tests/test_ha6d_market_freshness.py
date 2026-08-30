from __future__ import annotations

import unittest
from pathlib import Path


class HA6dMarketFreshnessContractTests(unittest.TestCase):
    def test_internal_query_accepts_success_and_partial(self):
        text = Path("app/api/internal.py").read_text()
        self.assertIn("PARTIAL", text)
        self.assertIn("GPW", text)
        self.assertIn("USA", text)

    def test_schema_exposes_market_sources_and_failed_count(self):
        text = Path("app/backend/schemas.py").read_text()
        self.assertIn("failed: int = 0", text)
        self.assertIn("gpw: HomeAssistantFreshnessSource", text)
        self.assertIn("usa: HomeAssistantFreshnessSource", text)

    def test_freshness_foundation_is_ha6d(self):
        route_text = Path("app/backend/routes/home_assistant.py").read_text()
        schema_text = Path("app/backend/schemas.py").read_text()
        self.assertIn('foundation="HA6d"', route_text)
        self.assertIn('foundation: Literal["HA6d"]', schema_text)

    def test_route_maps_gpw_and_usa(self):
        text = Path("app/backend/routes/home_assistant.py").read_text()
        self.assertIn('gpw=source("gpw", default_scope="GPW")', text)
        self.assertIn('usa=source("usa", default_scope="USA")', text)


if __name__ == "__main__":
    unittest.main()
