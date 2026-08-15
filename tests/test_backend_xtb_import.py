from __future__ import annotations

import unittest
from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings


class FakeAPI:
    closed = 0
    imported = 0

    def xtb_import_preview(self, *, filename, content):
        return {
            "file": filename, "size_bytes": len(content),
            "account_number": "54695441", "account_type": "ZWYKŁY",
            "row_count": 2, "trade_rows": 1, "cash_rows": 1,
            "operation_types": [{"name": "Deposit", "count": 1}],
            "warnings": [], "ready": True,
        }

    def xtb_import_file(self, *, filename, content, user_id=None):
        type(self).imported += 1
        return {
            "file": filename, "trades": 1, "cash": 1,
            "account_number": "54695441", "account_type": "ZWYKŁY",
            "source_rows": 2, "warnings": [],
        }

    def close(self):
        type(self).closed += 1


class BackendXTBImportTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.closed = 0
        FakeAPI.imported = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_preview_and_import_contract(self):
        with TestClient(self.app) as client:
            preview = client.post(
                "/api/v1/imports/xtb/preview?filename=report.csv",
                content=b"csv-data",
                headers={"Content-Type": "text/csv"},
            )
            imported = client.post(
                "/api/v1/imports/xtb?filename=report.csv",
                content=b"csv-data",
                headers={"Content-Type": "text/csv"},
            )
        self.assertEqual(preview.status_code, 200)
        self.assertTrue(preview.json()["ready"])
        self.assertEqual(imported.status_code, 200)
        self.assertEqual(imported.json()["trades"], 1)
        self.assertEqual(FakeAPI.imported, 1)
        self.assertEqual(FakeAPI.closed, 2)

    def test_openapi_is_typed(self):
        schema = self.app.openapi()
        self.assertIn("/api/v1/imports/xtb/preview", schema["paths"])
        self.assertIn("XTBImportPreviewResponse", schema["components"]["schemas"])
        self.assertIn("XTBImportResultResponse", schema["components"]["schemas"])
