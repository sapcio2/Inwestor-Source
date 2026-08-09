import unittest

from app.backend.schemas import CompositeDecisionDetailsResponse


class CompositeDecisionDetailsSchemaAlignmentTests(unittest.TestCase):
    def test_runtime_fields_are_declared(self):
        fields = CompositeDecisionDetailsResponse.model_fields

        for name in (
            "data_quality_status",
            "data_quality_label",
            "data_quality_reason",
            "decision_ready",
            "current_price",
            "fair_value",
        ):
            self.assertIn(name, fields)

    def test_schema_accepts_runtime_fields(self):
        payload = {}
        for name, field in CompositeDecisionDetailsResponse.model_fields.items():
            if field.is_required():
                ann = field.annotation
                if ann is str:
                    payload[name] = ""
                elif ann is int:
                    payload[name] = 0
                elif ann is float:
                    payload[name] = 0.0
                elif ann is bool:
                    payload[name] = False
                elif getattr(ann, "__origin__", None) is list:
                    payload[name] = []
                else:
                    payload[name] = None

        payload.update(
            {
                "data_quality_status": "HIGH",
                "data_quality_label": "WYSOKA",
                "data_quality_reason": "Pokrycie i pewność danych są wysokie.",
                "decision_ready": True,
                "current_price": 192.74,
                "fair_value": 323.5,
            }
        )

        item = CompositeDecisionDetailsResponse.model_validate(payload)

        self.assertEqual(item.data_quality_status, "HIGH")
        self.assertEqual(item.data_quality_label, "WYSOKA")
        self.assertTrue(item.decision_ready)
        self.assertEqual(item.current_price, 192.74)
        self.assertEqual(item.fair_value, 323.5)


if __name__ == "__main__":
    unittest.main()
