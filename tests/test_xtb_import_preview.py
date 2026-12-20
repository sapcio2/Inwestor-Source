from __future__ import annotations

import unittest
from unittest.mock import patch
from app.backend.xtb_import import preview_report, validate_upload
from app.core.services.account_type import AccountType


class XTBImportPreviewTests(unittest.TestCase):
    def test_preview_counts_supported_rows(self):
        rows = [
            {"Type": "Stock purchase"},
            {"Type": "Stock/ETF sale"},
            {"Type": "Stocks/ETF sale"},
            {"Type": "Dividend"},
            {"Type": "Unknown operation"},
        ]
        with patch("app.backend.xtb_import.read_report", return_value=("123", AccountType.IKE, rows)):
            result = preview_report("IKE_report.csv", b"content")
        self.assertEqual(result["trade_rows"], 3)
        self.assertEqual(result["cash_rows"], 1)
        self.assertTrue(result["ready"])
        self.assertTrue(result["warnings"])

    def test_upload_validation(self):
        self.assertEqual(validate_upload("report.csv", b"x"), "report.csv")
        with self.assertRaises(ValueError):
            validate_upload("report.txt", b"x")
        with self.assertRaises(ValueError):
            validate_upload("report.csv", b"")
