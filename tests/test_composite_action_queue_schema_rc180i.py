import unittest
from app.backend.schemas import CompositeActionQueueResponse
class T(unittest.TestCase):
    def test_schema(self):
        x=CompositeActionQueueResponse.model_validate({
            "items":[],"count":0,"source_count":0,"source_universe_count":0,
            "error_count":0,"counts":{"ANALYZE_NOW":0,"REVIEW":0,"MONITOR":0,"SKIP":0},
            "limit":15,"include_avoid":False,"automatic_trading":False})
        self.assertFalse(x.automatic_trading)
