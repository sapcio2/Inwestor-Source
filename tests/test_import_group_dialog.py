import unittest

from app.ui.dialogs.import_group_dialog import (
    ImportGroupDialog,
)


class ImportGroupDialogTest(unittest.TestCase):
    def test_normalized_values_removes_empty_and_duplicates(self):
        result = ImportGroupDialog._normalized_values(
            (
                "WIG20",
                "",
                " WIG20 ",
                "mWIG40",
                "MWIG40",
                "sWIG80",
            )
        )

        self.assertEqual(
            result,
            (
                "WIG20",
                "mWIG40",
                "sWIG80",
            ),
        )

    def test_normalized_values_preserves_display_names(self):
        result = ImportGroupDialog._normalized_values(
            (
                "NASDAQ100",
                "WIG20",
                "S&P500",
            )
        )

        self.assertEqual(
            result,
            (
                "NASDAQ100",
                "WIG20",
                "S&P500",
            ),
        )

    def test_normalized_values_accepts_non_string_values(self):
        result = ImportGroupDialog._normalized_values(
            (
                "WIG20",
                123,
                None,
            )
        )

        self.assertEqual(
            result,
            (
                "WIG20",
                "123",
                "None",
            ),
        )

    def test_category_for_group_recognizes_gpw_groups(self):
        for group_name in (
            "WIG20",
            "mWIG40",
            "sWIG80",
        ):
            with self.subTest(group_name=group_name):
                self.assertEqual(
                    ImportGroupDialog._category_for_group(
                        group_name,
                    ),
                    "GPW",
                )

    def test_category_for_group_recognizes_usa_groups(self):
        for group_name in (
            "Technology",
            "Dividend",
            "S&P500",
            "NASDAQ100",
        ):
            with self.subTest(group_name=group_name):
                self.assertEqual(
                    ImportGroupDialog._category_for_group(
                        group_name,
                    ),
                    "USA",
                )

    def test_category_for_group_is_case_insensitive(self):
        self.assertEqual(
            ImportGroupDialog._category_for_group(
                " nasdaq100 ",
            ),
            "USA",
        )
        self.assertEqual(
            ImportGroupDialog._category_for_group(
                " wig20 ",
            ),
            "GPW",
        )

    def test_unknown_group_is_placed_in_other_category(self):
        self.assertEqual(
            ImportGroupDialog._category_for_group(
                "ETF World",
            ),
            "Pozostałe",
        )

    def test_categorize_groups_builds_two_level_structure(self):
        result = ImportGroupDialog._categorize_groups(
            (
                "Dividend",
                "WIG20",
                "NASDAQ100",
                "mWIG40",
                "Technology",
                "sWIG80",
                "S&P500",
            )
        )

        self.assertEqual(
            result,
            (
                (
                    "GPW",
                    (
                        "WIG20",
                        "mWIG40",
                        "sWIG80",
                    ),
                ),
                (
                    "USA",
                    (
                        "Dividend",
                        "NASDAQ100",
                        "Technology",
                        "S&P500",
                    ),
                ),
            ),
        )

    def test_categorize_groups_adds_other_only_when_needed(self):
        result = ImportGroupDialog._categorize_groups(
            (
                "WIG20",
                "ETF World",
            )
        )

        self.assertEqual(
            result,
            (
                (
                    "GPW",
                    ("WIG20",),
                ),
                (
                    "Pozostałe",
                    ("ETF World",),
                ),
            ),
        )

    def test_categorize_groups_omits_empty_categories(self):
        result = ImportGroupDialog._categorize_groups(
            ("NASDAQ100",)
        )

        self.assertEqual(
            result,
            (
                (
                    "USA",
                    ("NASDAQ100",),
                ),
            ),
        )


if __name__ == "__main__":
    unittest.main()
