import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from app.ui.main_window import MainWindow


class MainWindowWatchlistGroupImportTest(unittest.TestCase):
    def test_import_group_cancel_does_not_start_import(self):
        window = MagicMock()

        dialog = MagicMock()
        dialog.show.return_value = None

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=dialog,
            ) as dialog_class,
            patch(
                "app.ui.main_window."
                "watchlist_service.import_group",
            ) as import_group,
        ):
            MainWindow.import_watchlist_group(window)

        dialog_class.assert_called_once_with(
            window,
            groups=["WIG20"],
        )
        dialog.show.assert_called_once_with()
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
            ) as dialog_class,
            patch(
                "app.ui.main_window.messagebox.showwarning",
            ) as showwarning,
        ):
            MainWindow.import_watchlist_group(window)

        dialog_class.assert_not_called()
        showwarning.assert_called_once_with(
            "Import grupy",
            "Brak dostępnych grup do importu.",
            parent=window,
        )
        window.refresh_watchlist.assert_not_called()

    def test_import_group_refreshes_watchlist_and_shows_summary(self):
        window = MagicMock()

        dialog = MagicMock()
        dialog.show.return_value = "WIG20"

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
                return_value=dialog,
            ),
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

    def test_import_group_error_does_not_refresh_watchlist(self):
        window = MagicMock()

        dialog = MagicMock()
        dialog.show.return_value = "WIG20"

        with (
            patch(
                "app.ui.main_window."
                "watchlist_service.available_groups",
                return_value=["WIG20"],
            ),
            patch(
                "app.ui.main_window.ImportGroupDialog",
                return_value=dialog,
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
