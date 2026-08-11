import unittest
from app.backend.xtb_import import validate_upload

class XTBXLSXUploadValidationTests(unittest.TestCase):
    def test_csv_and_xlsx_are_allowed(self):
        self.assertEqual(validate_upload("report.csv", b"x"), "report.csv")
        self.assertEqual(validate_upload("report.xlsx", b"x"), "report.xlsx")

    def test_other_extensions_are_rejected(self):
        with self.assertRaises(ValueError):
            validate_upload("report.xls", b"x")
        with self.assertRaises(ValueError):
            validate_upload("report.txt", b"x")

    def test_empty_xlsx_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_upload("report.xlsx", b"")

if __name__ == "__main__":
    unittest.main()
