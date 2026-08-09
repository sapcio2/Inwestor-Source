import unittest

from app.backend.schemas import FinancialStatementItemResponse


class FinancialStatementResponseSchemaAlignmentTests(unittest.TestCase):
    def _base_payload(self):
        return {
            "id": 1,
            "market": "GPW",
            "ticker": "TEST",
            "period_end": "2025-12-31",
            "period_type": "ANNUAL",
            "source": "TEST",
            "created_at": "2026-08-09T08:00:00",
            "updated_at": "2026-08-09T08:00:00",
        }

    def test_required_fields_exist(self):
        fields = FinancialStatementItemResponse.model_fields
        for name in (
            "accounts_receivable",
            "gross_profit",
            "property_plant_equipment",
            "depreciation",
            "sga_expense",
            "income_from_continuing_operations",
        ):
            self.assertIn(name, fields)

    def test_enriched_item_validates(self):
        payload = self._base_payload()
        payload.update(
            accounts_receivable=731_480_000.0,
            gross_profit=650_218_000.0,
            property_plant_equipment=831_941_000.0,
            depreciation=32_726_000.0,
            sga_expense=263_334_000.0,
            income_from_continuing_operations=232_899_000.0,
        )

        item = FinancialStatementItemResponse.model_validate(payload)

        self.assertEqual(item.accounts_receivable, 731_480_000.0)
        self.assertEqual(item.gross_profit, 650_218_000.0)
        self.assertEqual(item.property_plant_equipment, 831_941_000.0)
        self.assertEqual(item.depreciation, 32_726_000.0)
        self.assertEqual(item.sga_expense, 263_334_000.0)
        self.assertEqual(
            item.income_from_continuing_operations,
            232_899_000.0,
        )

    def test_enriched_fields_accept_none(self):
        payload = self._base_payload()
        payload.update(
            accounts_receivable=None,
            gross_profit=None,
            property_plant_equipment=None,
            depreciation=None,
            sga_expense=None,
            income_from_continuing_operations=None,
        )

        item = FinancialStatementItemResponse.model_validate(payload)

        self.assertIsNone(item.accounts_receivable)
        self.assertIsNone(item.gross_profit)
        self.assertIsNone(item.property_plant_equipment)
        self.assertIsNone(item.depreciation)
        self.assertIsNone(item.sga_expense)
        self.assertIsNone(item.income_from_continuing_operations)


if __name__ == "__main__":
    unittest.main()
