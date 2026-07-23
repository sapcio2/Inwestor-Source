from __future__ import annotations

import unittest

from app.ui.main_window import MainWindow


class DummyCommandCenter:
    def __init__(self):
        self.calls: list[bool] = []

    def refresh(
        self,
        *,
        force_refresh: bool = False,
    ):
        self.calls.append(force_refresh)


class RefreshCoordinatorTests(unittest.TestCase):
    def setUp(self):
        self.window = MainWindow.__new__(MainWindow)
        self.command_center = DummyCommandCenter()
        self.window.command_center = self.command_center

    def test_default_refresh_uses_cache(self):
        self.window.refresh_command_center()

        self.assertEqual(
            self.command_center.calls,
            [False],
        )

    def test_orders_changed_uses_cache(self):
        self.window.refresh_command_center(
            event_type="orders_changed",
        )

        self.assertEqual(
            self.command_center.calls,
            [False],
        )

    def test_xtb_import_forces_refresh(self):
        self.window.refresh_command_center(
            event_type="xtb_import",
        )

        self.assertEqual(
            self.command_center.calls,
            [True],
        )

    def test_quotes_updated_forces_refresh(self):
        self.window.refresh_command_center(
            event_type="quotes_updated",
        )

        self.assertEqual(
            self.command_center.calls,
            [True],
        )

    def test_unknown_event_uses_cache(self):
        self.window.refresh_command_center(
            event_type="unknown_event",
        )

        self.assertEqual(
            self.command_center.calls,
            [False],
        )

    def test_explicit_force_refresh_has_priority(self):
        self.window.refresh_command_center(
            event_type="orders_changed",
            force_refresh=True,
        )

        self.assertEqual(
            self.command_center.calls,
            [True],
        )

    def test_missing_command_center_is_safe(self):
        window = MainWindow.__new__(MainWindow)

        window.refresh_command_center(
            event_type="xtb_import",
        )

    def test_command_center_without_refresh_is_safe(self):
        self.window.command_center = object()

        self.window.refresh_command_center(
            event_type="quotes_updated",
        )


if __name__ == "__main__":
    unittest.main()
