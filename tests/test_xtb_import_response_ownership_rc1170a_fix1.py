import unittest

from pydantic import ValidationError

from app.backend.schemas import (
    XTBImportOwnershipResponse,
    XTBImportResultResponse,
)


class XTBImportResponseOwnershipRC1170aFix1Tests(unittest.TestCase):
    def valid_payload(self):
        return {
            "file": "IKE_55103617_2026-07-16_2026-08-16.xlsx",
            "trades": 0,
            "cash": 0,
            "account_number": "55103617",
            "account_type": "IKE",
            "source_rows": 34,
            "warnings": [],
            "ownership": {
                "imports": 1,
                "trades": 0,
                "cash_operations": 0,
            },
        }

    def test_result_response_accepts_ownership_metadata(self):
        model = XTBImportResultResponse.model_validate(self.valid_payload())

        self.assertIsInstance(model.ownership, XTBImportOwnershipResponse)
        self.assertEqual(model.ownership.imports, 1)
        self.assertEqual(model.ownership.trades, 0)
        self.assertEqual(model.ownership.cash_operations, 0)

    def test_result_response_keeps_strict_ownership_contract(self):
        payload = self.valid_payload()
        payload["ownership"]["unexpected"] = 1

        with self.assertRaises(ValidationError):
            XTBImportResultResponse.model_validate(payload)

    def test_result_response_still_forbids_unrelated_extra_fields(self):
        payload = self.valid_payload()
        payload["unexpected"] = True

        with self.assertRaises(ValidationError):
            XTBImportResultResponse.model_validate(payload)

    def test_legacy_payload_without_ownership_gets_zero_defaults(self):
        payload = self.valid_payload()
        del payload["ownership"]

        model = XTBImportResultResponse.model_validate(payload)

        self.assertEqual(model.ownership.imports, 0)
        self.assertEqual(model.ownership.trades, 0)
        self.assertEqual(model.ownership.cash_operations, 0)


if __name__ == "__main__":
    unittest.main()
