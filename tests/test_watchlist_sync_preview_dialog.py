import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.core.services.watchlist_group_sync_service import (
    SyncCompany,
    SyncPreview,
)
from app.ui.dialogs.watchlist_sync_preview_dialog import (
    WatchlistSyncPreviewDialog,
)


class WatchlistSyncPreviewDialogTest(unittest.TestCase):
    def test_summary_text_contains_all_counts(self):
        preview = SyncPreview(
            group_name="WIG20",
            companies=(
                SyncCompany(
                    ticker="AAA",
                    name="Alpha",
                    market="GPW",
                    currency="PLN",
                    status="ADD",
                ),
                SyncCompany(
                    ticker="BBB",
                    name="Beta",
                    market="GPW",
                    currency="PLN",
                    status="UPDATE",
                    changed_fields=("group_name",),
                ),
                SyncCompany(
                    ticker="CCC",
                    name="Gamma",
                    market="GPW",
                    currency="PLN",
                    status="UNCHANGED",
                ),
            ),
        )

        result = WatchlistSyncPreviewDialog._summary_text(
            preview,
        )

        self.assertIn("Grupa: WIG20", result)
        self.assertIn("Razem: 3", result)
        self.assertIn("Do dodania: 1", result)
        self.assertIn("Do aktualizacji: 1", result)
        self.assertIn("Bez zmian: 1", result)

    def test_changed_fields_text_maps_known_fields(self):
        result = (
            WatchlistSyncPreviewDialog._changed_fields_text(
                (
                    "name",
                    "market",
                    "currency",
                    "group_name",
                )
            )
        )

        self.assertEqual(
            result,
            "nazwa, rynek, waluta, grupa",
        )

    def test_changed_fields_text_preserves_unknown_fields(self):
        result = (
            WatchlistSyncPreviewDialog._changed_fields_text(
                ("custom_field",)
            )
        )

        self.assertEqual(
            result,
            "custom_field",
        )

    def test_changed_fields_text_returns_dash_when_empty(self):
        result = (
            WatchlistSyncPreviewDialog._changed_fields_text(
                ()
            )
        )

        self.assertEqual(result, "—")

    def test_company_values_maps_sync_company(self):
        company = SyncCompany(
            ticker="PKN",
            name="Orlen",
            market="GPW",
            currency="PLN",
            status="UPDATE",
            changed_fields=(
                "market",
                "group_name",
            ),
        )

        result = (
            WatchlistSyncPreviewDialog._company_values(
                company,
            )
        )

        self.assertEqual(
            result,
            (
                "PKN",
                "Orlen",
                "GPW",
                "PLN",
                "rynek, grupa",
            ),
        )

    def test_accept_sets_true_and_destroys_dialog(self):
        dialog = SimpleNamespace(
            result=False,
            destroy=MagicMock(),
        )

        WatchlistSyncPreviewDialog._accept(dialog)

        self.assertTrue(dialog.result)
        dialog.destroy.assert_called_once_with()

    def test_cancel_sets_false_and_destroys_dialog(self):
        dialog = SimpleNamespace(
            result=True,
            destroy=MagicMock(),
        )

        WatchlistSyncPreviewDialog._cancel(dialog)

        self.assertFalse(dialog.result)
        dialog.destroy.assert_called_once_with()

    def test_show_makes_dialog_modal_and_returns_result(self):
        dialog = SimpleNamespace(
            result=True,
            grab_set=MagicMock(),
            wait_window=MagicMock(),
        )

        result = WatchlistSyncPreviewDialog.show(dialog)

        dialog.grab_set.assert_called_once_with()
        dialog.wait_window.assert_called_once_with()
        self.assertTrue(result)

    def test_section_definitions_have_expected_order(self):
        self.assertEqual(
            WatchlistSyncPreviewDialog.SECTION_DEFINITIONS,
            (
                (
                    "to_add",
                    "Do dodania",
                    "Brak nowych instrumentów.",
                ),
                (
                    "to_update",
                    "Do aktualizacji",
                    (
                        "Brak instrumentów wymagających "
                        "aktualizacji."
                    ),
                ),
                (
                    "already_present",
                    "Bez zmian",
                    (
                        "Brak instrumentów już zgodnych "
                        "z grupą."
                    ),
                ),
            ),
        )

    def test_build_adds_three_sections(self):
        preview = SyncPreview(
            group_name="WIG20",
            companies=(),
        )

        dialog = SimpleNamespace(
            preview=preview,
            _summary_text=(
                WatchlistSyncPreviewDialog._summary_text
            ),
            _accept=MagicMock(),
            _cancel=MagicMock(),
            SECTION_DEFINITIONS=(
                (
                    "to_add",
                    "Do dodania",
                    "Brak nowych instrumentów.",
                ),
                (
                    "to_update",
                    "Do aktualizacji",
                    "Brak aktualizacji.",
                ),
                (
                    "already_present",
                    "Bez zmian",
                    "Brak zgodnych.",
                ),
            ),
            _add_section=MagicMock(),
            import_button=MagicMock(),
        )

        with (
            patch(
                "app.ui.dialogs."
                "watchlist_sync_preview_dialog.ttk.Frame"
            ) as frame_class,
            patch(
                "app.ui.dialogs."
                "watchlist_sync_preview_dialog.ttk.Label"
            ),
            patch(
                "app.ui.dialogs."
                "watchlist_sync_preview_dialog.ttk.Notebook"
            ) as notebook_class,
            patch(
                "app.ui.dialogs."
                "watchlist_sync_preview_dialog.ttk.Button"
            ) as button_class,
        ):
            container = MagicMock()
            frame_class.return_value = container

            notebook = MagicMock()
            notebook_class.return_value = notebook

            cancel_button = MagicMock()
            import_button = MagicMock()
            button_class.side_effect = (
                cancel_button,
                import_button,
            )

            WatchlistSyncPreviewDialog._build(dialog)

        self.assertEqual(
            dialog._add_section.call_count,
            3,
        )
        dialog._add_section.assert_any_call(
            title="Do dodania",
            companies=preview.to_add,
            empty_text="Brak nowych instrumentów.",
        )
        dialog._add_section.assert_any_call(
            title="Do aktualizacji",
            companies=preview.to_update,
            empty_text="Brak aktualizacji.",
        )
        dialog._add_section.assert_any_call(
            title="Bez zmian",
            companies=preview.already_present,
            empty_text="Brak zgodnych.",
        )


if __name__ == "__main__":
    unittest.main()
