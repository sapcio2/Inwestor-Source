import unittest

from app.core.services.refresh_events import (
    RefreshEvent,
    normalize_refresh_event,
)


class RefreshEventTests(unittest.TestCase):
    def test_known_events(self):
        self.assertEqual(
            normalize_refresh_event("orders_changed"),
            RefreshEvent.ORDERS_CHANGED,
        )
        self.assertEqual(
            normalize_refresh_event("xtb_import"),
            RefreshEvent.XTB_IMPORT,
        )
        self.assertEqual(
            normalize_refresh_event("quotes_updated"),
            RefreshEvent.QUOTES_UPDATED,
        )

    def test_default_event(self):
        self.assertEqual(
            normalize_refresh_event(None),
            RefreshEvent.DEFAULT,
        )
        self.assertEqual(
            normalize_refresh_event(""),
            RefreshEvent.DEFAULT,
        )

    def test_unknown_event(self):
        self.assertEqual(
            normalize_refresh_event("foobar"),
            RefreshEvent.DEFAULT,
        )


if __name__ == "__main__":
    unittest.main()
