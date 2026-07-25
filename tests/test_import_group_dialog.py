import unittest

from app.ui.dialogs.import_group_dialog import ImportGroupDialog


class ImportGroupDialogTest(unittest.TestCase):
    def test_normalized_values_removes_empty_and_duplicates(self):
        result = ImportGroupDialog._normalized_values(
            (
                "WIG20",
                "",
                " WIG20 ",
                "mWIG40",
                " ",
                "sWIG80",
            )
        )

        self.assertEqual(
            result,
            ("WIG20", "mWIG40", "sWIG80"),
        )

    def test_normalized_values_preserves_order(self):
        result = ImportGroupDialog._normalized_values(
            (
                "NASDAQ-100",
                "WIG20",
                "S&P 500",
            )
        )

        self.assertEqual(
            result,
            ("NASDAQ-100", "WIG20", "S&P 500"),
        )

    def test_normalized_values_converts_values_to_strings(self):
        result = ImportGroupDialog._normalized_values(
            (
                "WIG20",
                123,
            )
        )

        self.assertEqual(
            result,
            ("WIG20", "123"),
        )


if __name__ == "__main__":
    unittest.main()
