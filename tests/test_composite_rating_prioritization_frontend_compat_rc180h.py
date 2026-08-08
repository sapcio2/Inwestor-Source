import unittest
from pathlib import Path

class T(unittest.TestCase):
    def test_historical_import_prefix_survives(self):
        app = Path("app/frontend/app.js").read_text()
        self.assertIn(
            'import { getCompositeRating, getCashReserveSetting, saveCashReserveSetting,',
            app,
        )

    def test_priority_api_is_top_level_export(self):
        api = Path("app/frontend/api.js").read_text()
        self.assertIn("export async function getCompositeRatingPriorities(", api)
        self.assertIn("/composite-rating/priorities?", api)
