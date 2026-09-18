from datetime import datetime
import unittest
from zoneinfo import ZoneInfo

from app.backend.routes.home_assistant import _ha10d1_has_refresh_opportunity

WARSAW = ZoneInfo("Europe/Warsaw")

class HA10d1RuntimeFreshnessFix2Tests(unittest.TestCase):
    def test_evening_start_no_false_gpw_opportunity(self):
        self.assertFalse(_ha10d1_has_refresh_opportunity(
            datetime(2026,9,18,20,0,tzinfo=WARSAW),
            datetime(2026,9,18,17,20,tzinfo=WARSAW), "GPW"))

    def test_gpw_crossed_slot_is_opportunity(self):
        self.assertTrue(_ha10d1_has_refresh_opportunity(
            datetime(2026,9,18,16,21,tzinfo=WARSAW),
            datetime(2026,9,18,16,2,tzinfo=WARSAW), "GPW"))

    def test_gpw_slot_has_five_minute_grace(self):
        self.assertFalse(_ha10d1_has_refresh_opportunity(
            datetime(2026,9,18,16,18,tzinfo=WARSAW),
            datetime(2026,9,18,16,2,tzinfo=WARSAW), "GPW"))

    def test_usa_evening_runtime_has_opportunity(self):
        self.assertTrue(_ha10d1_has_refresh_opportunity(
            datetime(2026,9,18,17,40,tzinfo=WARSAW),
            datetime(2026,9,18,17,20,tzinfo=WARSAW), "USA"))

    def test_weekend_has_no_opportunity(self):
        start=datetime(2026,9,19,8,0,tzinfo=WARSAW)
        now=datetime(2026,9,20,21,0,tzinfo=WARSAW)
        self.assertFalse(_ha10d1_has_refresh_opportunity(now,start,"GPW"))
        self.assertFalse(_ha10d1_has_refresh_opportunity(now,start,"USA"))

if __name__ == "__main__":
    unittest.main()
