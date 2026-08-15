from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]

class AutomationScheduleTimestampFormatRC1130hFix2Tests(unittest.TestCase):
    def source(self):
        return (ROOT/"app/frontend/automation.js").read_text(encoding="utf-8")
    def test_formatter_exists_before_class(self):
        s=self.source()
        self.assertLess(s.index("function formatScheduleTimestamp("), s.index("export class AutomationView"))
    def test_polish_human_readable_format(self):
        self.assertIn("${day}.${month}.${year} ${hour}:${minute} ${zone}", self.source())
    def test_cest_and_cet_supported(self):
        s=self.source()
        self.assertIn('offset === "+02:00" ? "CEST"', s)
        self.assertIn('offset === "+01:00" ? "CET"', s)
    def test_all_fields_use_formatter(self):
        s=self.source()
        for x in ("next_full_update","next_gpw_quotes","next_usa_quotes"):
            self.assertIn(f"formatScheduleTimestamp(operational.{x})", s)

if __name__=="__main__":
    unittest.main()
