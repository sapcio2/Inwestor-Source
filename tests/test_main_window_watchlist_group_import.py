import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.ui.main_window import MainWindow


class MainWindowWatchlistGroupImportTest(unittest.TestCase):
    def test_import_group_cancel_does_not_start_preview(self):
        window = MagicMock()
        group_dialog = MagicMock()
        group_dialog.show.return_value = None

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=group_dialog,
            ) as group_dialog_class,
            patch(
                "app.ui.main_window."
                "watchlist_service.preview_group_sync",
            ) as preview_group_sync,
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
            ) as import_group,
        ):
            MainWindow.import_watchlist_group(window)

        group_dialog_class.assert_called_once_with(
            window,
            groups=["WIG20"],
        )
        group_dialog.show.assert_called_once_with()
        preview_group_sync.assert_not_called()
        import_group.assert_not_called()
        window.refresh_watchlist.assert_not_called()

    def test_import_group_shows_warning_when_no_groups_exist(self):
        window = MagicMock()

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=[],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
            ) as group_dialog_class,
            patch(
                "app.ui.main_window."
                "WatchlistSyncPreviewDialog",
            ) as preview_dialog_class,
            patch(
                "app.ui.main_window.messagebox.showwarning",
            ) as showwarning,
        ):
            MainWindow.import_watchlist_group(window)

        group_dialog_class.assert_not_called()
        preview_dialog_class.assert_not_called()
        showwarning.assert_called_once_with(
            "Import grupy",
            "Brak dostępnych grup do importu.",
            parent=window,
        )
        window.refresh_watchlist.assert_not_called()

    def test_preview_cancel_does_not_import_group(self):
        window = MagicMock()
        group_dialog = MagicMock()
        group_dialog.show.return_value = "WIG20"

        preview = SimpleNamespace(group_name="WIG20")
        preview_dialog = MagicMock()
        preview_dialog.show.return_value = False

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=group_dialog,
            ),
            patch(
                "app.ui.main_window."
                "watchlist_service.preview_group_sync",
                return_value=preview,
            ) as preview_group_sync,
            patch(
                "app.ui.main_window."
                "WatchlistSyncPreviewDialog",
                return_value=preview_dialog,
            ) as preview_dialog_class,
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
            ) as import_group,
        ):
            MainWindow.import_watchlist_group(window)

        preview_group_sync.assert_called_once_with("WIG20")
        preview_dialog_class.assert_called_once_with(
            window,
            preview=preview,
        )
        preview_dialog.show.assert_called_once_with()
        import_group.assert_not_called()
        window.refresh_watchlist.assert_not_called()

    def test_import_group_refreshes_watchlist_and_shows_summary(self):
        window = MagicMock()
        group_dialog = MagicMock()
        group_dialog.show.return_value = "WIG20"

        preview = SimpleNamespace(group_name="WIG20")
        preview_dialog = MagicMock()
        preview_dialog.show.return_value = True

        result = SimpleNamespace(
            group_name="WIG20",
            added=18,
            updated=1,
            skipped=1,
        )

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=group_dialog,
            ),
            patch(
                "app.ui.main_window."
                "watchlist_service.preview_group_sync",
                return_value=preview,
            ) as preview_group_sync,
            patch(
                "app.ui.main_window."
                "WatchlistSyncPreviewDialog",
                return_value=preview_dialog,
            ) as preview_dialog_class,
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
                return_value=result,
            ) as import_group,
            patch(
                "app.ui.main_window.messagebox.showinfo",
            ) as showinfo,
        ):
            MainWindow.import_watchlist_group(window)

        preview_group_sync.assert_called_once_with("WIG20")
        preview_dialog_class.assert_called_once_with(
            window,
            preview=preview,
        )
        preview_dialog.show.assert_called_once_with()
        import_group.assert_called_once_with("WIG20")
        window.refresh_watchlist.assert_called_once_with()
        showinfo.assert_called_once_with(
            "Import grupy zakończony",
            (
                "Grupa: WIG20\n\n"
                "Dodano: 18\n"
                "Zaktualizowano: 1\n"
                "Pominięto: 1"
            ),
            parent=window,
        )

    def test_preview_error_does_not_open_preview_dialog(self):
        window = MagicMock()
        group_dialog = MagicMock()
        group_dialog.show.return_value = "WIG20"

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=group_dialog,
            ),
            patch(
                "app.ui.main_window."
                "watchlist_service.preview_group_sync",
                side_effect=RuntimeError("Błąd podglądu"),
            ),
            patch(
                "app.ui.main_window."
                "WatchlistSyncPreviewDialog",
            ) as preview_dialog_class,
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
            ) as import_group,
            patch(
                "app.ui.main_window.messagebox.showerror",
            ) as showerror,
        ):
            MainWindow.import_watchlist_group(window)

        showerror.assert_called_once_with(
            "Podgląd importu grupy",
            "Błąd podglądu",
            parent=window,
        )
        preview_dialog_class.assert_not_called()
        import_group.assert_not_called()
        window.refresh_watchlist.assert_not_called()

    def test_import_group_error_does_not_refresh_watchlist(self):
        window = MagicMock()
        group_dialog = MagicMock()
        group_dialog.show.return_value = "WIG20"

        preview = SimpleNamespace(group_name="WIG20")
        preview_dialog = MagicMock()
        preview_dialog.show.return_value = True

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=group_dialog,
            ),
            patch(
                "app.ui.main_window."
                "watchlist_service.preview_group_sync",
                return_value=preview,
            ),
            patch(
                "app.ui.main_window."
                "WatchlistSyncPreviewDialog",
                return_value=preview_dialog,
            ),
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
                side_effect=RuntimeError("Błąd importu"),
            ),
            patch(
                "app.ui.main_window.messagebox.showerror",
            ) as showerror,
        ):
            MainWindow.import_watchlist_group(window)

        showerror.assert_called_once_with(
            "Import grupy",
            "Błąd importu",
            parent=window,
        )
        window.refresh_watchlist.assert_not_called()


if __name__ == "__main__":
    unittest.main()
