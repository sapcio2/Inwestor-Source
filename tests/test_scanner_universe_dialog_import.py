import unittest

from app.data.watchlist_groups import get_group_names
from app.ui.scanner_universe_dialog import (
    ScannerUniverseDialog,
    WATCHLIST_SOURCE,
)


class ScannerUniverseDialogImportTests(unittest.TestCase):
    def test_import_sources_include_registry_groups(self):
        sources = ScannerUniverseDialog.import_sources()

        for group_name in get_group_names():
            self.assertIn(group_name, sources)

    def test_import_sources_include_active_watchlist(self):
        self.assertIn(
            WATCHLIST_SOURCE,
            ScannerUniverseDialog.import_sources(),
        )

    def test_watchlist_source_is_last(self):
        self.assertEqual(
            ScannerUniverseDialog.import_sources()[-1],
            WATCHLIST_SOURCE,
        )


if __name__ == "__main__":
    unittest.main()
