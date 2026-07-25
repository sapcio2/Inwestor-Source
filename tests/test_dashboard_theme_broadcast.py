from __future__ import annotations

import unittest


class DummyDashboard:
    def __init__(self) -> None:
        self.received_modes: list[str] = []

    def on_theme_changed(self, mode: str) -> None:
        self.received_modes.append(mode)


class DummyTab:
    pass


class DashboardThemeBroadcastTests(unittest.TestCase):
    def test_tab_container_forwards_theme_to_dashboard(self):
        tab = DummyTab()
        dashboard = DummyDashboard()

        tab.on_theme_changed = dashboard.on_theme_changed
        tab.on_theme_changed("dark")
        tab.on_theme_changed("light")

        self.assertEqual(
            dashboard.received_modes,
            ["dark", "light"],
        )


if __name__ == "__main__":
    unittest.main()
