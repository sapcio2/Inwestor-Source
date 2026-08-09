from pathlib import Path
import re
import unittest


class CompositeDecisionDetailsSchemaContractTests(unittest.TestCase):
    def test_builder_fields_have_schema_contract(self):
        builder = Path(
            "app/backend/composite_decision_details.py"
        ).read_text(encoding="utf-8")

        schema = Path(
            "app/backend/schemas.py"
        ).read_text(encoding="utf-8")

        match = re.search(
            r"(?ms)^class CompositeDecisionDetailsResponse\(StrictModel\):\n"
            r"(?P<body>.*?)(?=^class \w|\Z)",
            schema,
        )
        self.assertIsNotNone(match)
        body = match.group("body")

        for name in (
            "data_quality_status",
            "data_quality_label",
            "data_quality_reason",
            "decision_ready",
            "current_price",
            "fair_value",
        ):
            self.assertIn(f'"{name}"', builder)
            self.assertRegex(body, rf"(?m)^\s+{name}\s*:")


if __name__ == "__main__":
    unittest.main()
