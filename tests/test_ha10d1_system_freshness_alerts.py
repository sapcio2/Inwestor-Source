from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest
from unittest.mock import Mock

from app.backend.routes.home_assistant import _ha10d1_system_alerts


class T(unittest.TestCase):
    def api(
        self,
        *,
        db="OK",
        full=None,
        gpw_status="SUCCESS",
        usa_status="SUCCESS",
        gpw_failed=0,
        usa_failed=0,
    ):
        recent = datetime.now(timezone.utc).isoformat()
        api = Mock()
        api.health.return_value = {
            "database": db,
            "schema_version": 408,
        }
        api.home_assistant_freshness.return_value = {
            "full_update": {
                "status": "SUCCESS",
                "finished_at": full if full is not None else recent,
                "scope": "FULL",
                "updated": 0,
                "targets": 0,
                "failed": 0,
            },
            "gpw": {
                "status": gpw_status,
                "finished_at": recent,
                "scope": "GPW",
                "updated": 10,
                "targets": 10,
                "failed": gpw_failed,
            },
            "usa": {
                "status": usa_status,
                "finished_at": recent,
                "scope": "USA",
                "updated": 10,
                "targets": 10,
                "failed": usa_failed,
            },
        }
        return api

    def test_ok(self):
        result = _ha10d1_system_alerts(self.api())
        self.assertEqual(result["overall"], "OK")
        self.assertEqual(result["alert_count"], 0)

    def test_full_stale(self):
        old = (datetime.now(timezone.utc) - timedelta(hours=72)).isoformat()
        result = _ha10d1_system_alerts(self.api(full=old))
        self.assertTrue(
            any(item["code"] == "FULL_UPDATE_STALE" for item in result["alerts"])
        )

    def test_partial_quotes(self):
        result = _ha10d1_system_alerts(
            self.api(gpw_status="PARTIAL", gpw_failed=2)
        )
        self.assertTrue(
            any(item["code"] == "GPW_QUOTES_PARTIAL" for item in result["alerts"])
        )

    def test_database_critical(self):
        result = _ha10d1_system_alerts(self.api(db="ERROR"))
        self.assertEqual(result["overall"], "CRITICAL")
        self.assertTrue(
            any(item["code"] == "DATABASE_NOT_OK" for item in result["alerts"])
        )

    def test_route_contract_present(self):
        source = Path("app/backend/routes/home_assistant.py").read_text()
        self.assertIn('"/system-alerts"', source)
        self.assertIn('"foundation":"HA10d.1"', source)
        self.assertIn("api.home_assistant_freshness()", source)


if __name__ == "__main__":
    unittest.main()
