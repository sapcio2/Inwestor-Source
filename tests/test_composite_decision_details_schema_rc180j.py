import unittest
from app.backend.schemas import CompositeDecisionDetailsResponse
class T(unittest.TestCase):
    def test_schema(self):
        x=CompositeDecisionDetailsResponse.model_validate({
            "market":"GPW","ticker":"PZU","score":57.1,"rating":"HOLD",
            "coverage_pct":100,"confidence_pct":72,"available_components":4,"total_components":4,
            "priority_action":"WATCH","priority_reason":"x","queue_action":"REVIEW",
            "components":[],"strengths":[],"weaknesses":[],"follow_up":[],"diagnostics":[],
            "automatic_trading":False})
        self.assertFalse(x.automatic_trading)
