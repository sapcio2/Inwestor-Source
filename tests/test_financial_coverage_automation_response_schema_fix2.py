from __future__ import annotations

import unittest

from app.backend.schemas import FinancialStatementCoverageBatchResponse


class FinancialCoverageAutomationResponseSchemaFix2Tests(unittest.TestCase):
    def test_response_accepts_already_covered_from_service(self):
        payload = {
            "market": "USA",
            "eligible_targets": 518,
            "covered_targets": 326,
            "already_covered": 326,
            "coverage_pct": 62.9,
            "recently_checked": 0,
            "retry_deferred": 0,
            "completed_targets": 326,
            "missing_targets": 192,
            "pending_targets": 192,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "remaining": 192,
            "items": [],
        }
        model = FinancialStatementCoverageBatchResponse.model_validate(payload)
        self.assertEqual(model.already_covered, 326)
        self.assertEqual(model.eligible_targets, 518)

    def test_already_covered_keeps_backward_compatible_default(self):
        payload = {
            "market": "USA",
            "eligible_targets": 10,
            "covered_targets": 0,
            "coverage_pct": 0.0,
            "recently_checked": 0,
            "retry_deferred": 0,
            "completed_targets": 0,
            "missing_targets": 10,
            "pending_targets": 10,
            "processed": 0,
            "successful": 0,
            "failed": 0,
            "saved_count": 0,
            "remaining": 10,
            "items": [],
        }
        model = FinancialStatementCoverageBatchResponse.model_validate(payload)
        self.assertEqual(model.already_covered, 0)


if __name__ == "__main__":
    unittest.main()
