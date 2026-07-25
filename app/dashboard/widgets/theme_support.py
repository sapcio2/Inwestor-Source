"""
Wspólne wsparcie motywów widgetów Dashboardu.
================================================

Mixin przechowuje aktualny DashboardTheme i udostępnia jego
najczęściej używane części pod spójnymi nazwami.

Nie odświeża danych i nie przebudowuje kontrolek. Konkretne widgety
same decydują, jak zareagować na zmianę motywu.
"""

from __future__ import annotations

from app.dashboard.theme import (
    DashboardTheme,
    get_dashboard_theme,
)


class DashboardThemeMixin:
    """Wspólny mechanizm wyboru motywu widgetów Dashboardu."""

    theme: DashboardTheme

    def _set_dashboard_theme(
        self,
        mode: str = "light",
    ) -> DashboardTheme:
        """Ustawia motyw i udostępnia jego sekcje jako atrybuty."""

        theme = get_dashboard_theme(mode)

        self.theme = theme
        self.palette = theme.palette
        self.fonts = theme.fonts
        self.spacing = theme.spacing
        self.layout = theme.layout
        self.status_colors = theme.status
        self.badges = theme.badges
        self.cards = theme.cards

        return theme
