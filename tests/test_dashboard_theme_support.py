from __future__ import annotations

import unittest

from app.dashboard.widgets.theme_support import (
    DashboardThemeMixin,
)


class DummyDashboardWidget(DashboardThemeMixin):
    pass


class DashboardThemeMixinTests(unittest.TestCase):
    def test_default_theme_is_light(self):
        widget = DummyDashboardWidget()

        theme = widget._set_dashboard_theme()

        self.assertEqual(theme.mode, "light")
        self.assertEqual(widget.theme.mode, "light")
        self.assertIs(widget.palette, theme.palette)
        self.assertIs(widget.fonts, theme.fonts)
        self.assertIs(widget.spacing, theme.spacing)
        self.assertIs(widget.layout, theme.layout)
        self.assertIs(widget.status_colors, theme.status)
        self.assertIs(widget.badges, theme.badges)
        self.assertIs(widget.cards, theme.cards)

    def test_dark_theme_is_selected(self):
        widget = DummyDashboardWidget()

        light_theme = widget._set_dashboard_theme("light")
        dark_theme = widget._set_dashboard_theme("dark")

        self.assertEqual(dark_theme.mode, "dark")
        self.assertEqual(widget.theme.mode, "dark")
        self.assertNotEqual(
            light_theme.palette.card_bg,
            dark_theme.palette.card_bg,
        )
        self.assertEqual(
            widget.palette.card_bg,
            dark_theme.palette.card_bg,
        )

    def test_unknown_mode_falls_back_to_light(self):
        widget = DummyDashboardWidget()

        theme = widget._set_dashboard_theme("nieznany")

        self.assertEqual(theme.mode, "light")
        self.assertEqual(widget.theme.mode, "light")

    def test_theme_can_be_changed_repeatedly(self):
        widget = DummyDashboardWidget()

        widget._set_dashboard_theme("dark")
        self.assertEqual(widget.theme.mode, "dark")

        widget._set_dashboard_theme("light")
        self.assertEqual(widget.theme.mode, "light")

        widget._set_dashboard_theme("dark")
        self.assertEqual(widget.theme.mode, "dark")


if __name__ == "__main__":
    unittest.main()
