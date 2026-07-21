"""
Dashboard Theme
===============

Wspólny system wyglądu Dashboardu Inwestora 4.0.

RC1.16.0b.1:
- centralna typografia Dashboardu,
- wspólne odstępy i wymiary,
- semantyczna paleta kolorów,
- obsługa jasnego i ciemnego motywu,
- brak zależności od logiki biznesowej widgetów,
- wspólne style statusów, badge i kart informacyjnych.

Kolory bazowe są pobierane z app.ui.theme.
Widgety Dashboardu nie powinny definiować własnych kopii
globalnej palety aplikacji.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from app.ui.theme import DARK, LIGHT


ThemeMode = Literal["light", "dark"]
FontDefinition = tuple[str, int] | tuple[str, int, str]


@dataclass(frozen=True)
class DashboardFonts:
    """Typografia używana przez widgety Dashboardu."""

    family: str = "Segoe UI"

    screen_title_size: int = 20
    panel_title_size: int = 10
    decision_title_size: int = 12
    ticker_size: int = 15
    section_title_size: int = 10
    body_size: int = 9
    small_size: int = 8
    metric_size: int = 8
    metric_value_size: int = 10

    @property
    def screen_title(self) -> FontDefinition:
        return (
            self.family,
            self.screen_title_size,
            "bold",
        )

    @property
    def panel_title(self) -> FontDefinition:
        return (
            self.family,
            self.panel_title_size,
            "bold",
        )

    @property
    def decision_title(self) -> FontDefinition:
        """Wyróżniony nagłówek głównego panelu decyzyjnego."""

        return (
            self.family,
            self.decision_title_size,
            "bold",
        )

    @property
    def ticker(self) -> FontDefinition:
        return (
            self.family,
            self.ticker_size,
            "bold",
        )

    @property
    def section_title(self) -> FontDefinition:
        return (
            self.family,
            self.section_title_size,
            "bold",
        )

    @property
    def body(self) -> FontDefinition:
        return (
            self.family,
            self.body_size,
        )

    @property
    def body_bold(self) -> FontDefinition:
        return (
            self.family,
            self.body_size,
            "bold",
        )

    @property
    def small(self) -> FontDefinition:
        return (
            self.family,
            self.small_size,
        )

    @property
    def small_bold(self) -> FontDefinition:
        return (
            self.family,
            self.small_size,
            "bold",
        )

    @property
    def metric(self) -> FontDefinition:
        return (
            self.family,
            self.metric_size,
            "bold",
        )

    @property
    def metric_value(self) -> FontDefinition:
        return (
            self.family,
            self.metric_value_size,
            "bold",
        )


@dataclass(frozen=True)
class DashboardSpacing:
    """Wspólne odstępy wewnętrzne i zewnętrzne."""

    page: int = 16
    panel: int = 10
    card_x: int = 8
    card_y: int = 8

    section: int = 12
    block: int = 6
    compact: int = 4
    tiny: int = 2

    column_gap: int = 6
    card_gap: int = 6

    badge_x: int = 6
    badge_y: int = 3

    @property
    def section_bottom(self) -> tuple[int, int]:
        return (0, self.section)

    @property
    def block_bottom(self) -> tuple[int, int]:
        return (0, self.block)

    @property
    def compact_bottom(self) -> tuple[int, int]:
        return (0, self.compact)


@dataclass(frozen=True)
class DashboardLayout:
    """Wymiary i ograniczenia elementów Dashboardu."""

    purchase_canvas_height: int = 300
    max_purchase_rows: int = 10

    purchase_text_wrap: int = 440
    decision_text_wrap: int = 420

    tree_row_height: int = 26
    separator_height: int = 1

    left_column_weight: int = 10
    middle_column_weight: int = 11
    right_column_weight: int = 13


@dataclass(frozen=True)
class DashboardPalette:
    """Semantyczna paleta kolorów Dashboardu."""

    background: str
    surface: str
    surface_alt: str
    text: str
    muted: str
    accent: str
    accent_hover: str
    border: str

    positive_bg: str
    positive_fg: str

    warning_bg: str
    warning_fg: str

    negative_bg: str
    negative_fg: str

    info_bg: str
    info_fg: str

    neutral_bg: str
    neutral_fg: str

    card_bg: str
    order_bg: str
    order_fg: str
    separator: str


@dataclass(frozen=True)
class DashboardStatusColors:
    """Kolory semantycznych stanów prezentowanych na Dashboardzie."""

    ok_fg: str
    ok_bg: str

    attention_fg: str
    attention_bg: str

    critical_fg: str
    critical_bg: str

    info_fg: str
    info_bg: str


@dataclass(frozen=True)
class DashboardBadges:
    """Kolory wspólnych etykiet i badge Dashboardu."""

    positive_bg: str
    positive_fg: str

    warning_bg: str
    warning_fg: str

    negative_bg: str
    negative_fg: str

    info_bg: str
    info_fg: str

    neutral_bg: str
    neutral_fg: str


@dataclass(frozen=True)
class DashboardCards:
    """Kolory wspólnych kart informacyjnych Dashboardu."""

    critical_bg: str
    critical_fg: str

    important_bg: str
    important_fg: str

    action_bg: str
    action_fg: str

    assistant_bg: str
    assistant_fg: str

    score_track_bg: str
    separator: str


@dataclass(frozen=True)
class DashboardTheme:
    """Kompletny zestaw parametrów wyglądu Dashboardu."""

    mode: ThemeMode
    palette: DashboardPalette
    fonts: DashboardFonts
    spacing: DashboardSpacing
    layout: DashboardLayout
    status: DashboardStatusColors
    badges: DashboardBadges
    cards: DashboardCards


def _base_colors(
    mode: ThemeMode,
) -> Mapping[str, str]:
    """Zwraca globalną paletę aplikacji dla wskazanego trybu."""

    return DARK if mode == "dark" else LIGHT


def _build_light_palette(
    colors: Mapping[str, str],
) -> DashboardPalette:
    """Buduje semantyczną paletę jasnego Dashboardu."""

    return DashboardPalette(
        background=colors["background"],
        surface=colors["surface"],
        surface_alt=colors["surface_alt"],
        text=colors["text"],
        muted=colors["muted"],
        accent=colors["accent"],
        accent_hover=colors["accent_hover"],
        border=colors["border"],
        positive_bg=colors["positive"],
        positive_fg="#0A6B2D",
        warning_bg=colors["warning"],
        warning_fg="#8A5200",
        negative_bg=colors["negative"],
        negative_fg="#B42318",
        info_bg="#DCEBFA",
        info_fg="#0F5C9D",
        neutral_bg=colors["surface_alt"],
        neutral_fg="#44505C",
        card_bg="#F7F8FA",
        order_bg="#F1F3F5",
        order_fg="#263238",
        separator=colors["border"],
    )


def _build_dark_palette(
    colors: Mapping[str, str],
) -> DashboardPalette:
    """Buduje semantyczną paletę ciemnego Dashboardu."""

    return DashboardPalette(
        background=colors["background"],
        surface=colors["surface"],
        surface_alt=colors["surface_alt"],
        text=colors["text"],
        muted=colors["muted"],
        accent=colors["accent"],
        accent_hover=colors["accent_hover"],
        border=colors["border"],
        positive_bg=colors["positive"],
        positive_fg="#A9E8BC",
        warning_bg=colors["warning"],
        warning_fg="#FFE09A",
        negative_bg=colors["negative"],
        negative_fg="#FFB4AE",
        info_bg="#243E5A",
        info_fg="#A9D3FF",
        neutral_bg=colors["surface_alt"],
        neutral_fg=colors["muted"],
        card_bg=colors["surface"],
        order_bg=colors["surface_alt"],
        order_fg=colors["text"],
        separator=colors["border"],
    )


def _build_status_colors(
    palette: DashboardPalette,
) -> DashboardStatusColors:
    """Buduje semantyczne kolory stanów Dashboardu."""

    return DashboardStatusColors(
        ok_fg=palette.positive_fg,
        ok_bg=palette.positive_bg,
        attention_fg=palette.warning_fg,
        attention_bg=palette.warning_bg,
        critical_fg=palette.negative_fg,
        critical_bg=palette.negative_bg,
        info_fg=palette.info_fg,
        info_bg=palette.info_bg,
    )


def _build_badges(
    palette: DashboardPalette,
) -> DashboardBadges:
    """Buduje wspólną paletę badge Dashboardu."""

    return DashboardBadges(
        positive_bg=palette.positive_bg,
        positive_fg=palette.positive_fg,
        warning_bg=palette.warning_bg,
        warning_fg=palette.warning_fg,
        negative_bg=palette.negative_bg,
        negative_fg=palette.negative_fg,
        info_bg=palette.info_bg,
        info_fg=palette.info_fg,
        neutral_bg=palette.neutral_bg,
        neutral_fg=palette.neutral_fg,
    )


def _build_cards(
    palette: DashboardPalette,
) -> DashboardCards:
    """Buduje wspólne style kart informacyjnych."""

    return DashboardCards(
        critical_bg=palette.negative_bg,
        critical_fg=palette.negative_fg,
        important_bg=palette.warning_bg,
        important_fg=palette.warning_fg,
        action_bg=palette.info_bg,
        action_fg=palette.info_fg,
        assistant_bg=palette.surface_alt,
        assistant_fg=palette.text,
        score_track_bg=palette.neutral_bg,
        separator=palette.separator,
    )


def get_dashboard_theme(
    mode: str = "light",
) -> DashboardTheme:
    """
    Zwraca kompletny motyw Dashboardu.

    Nieznana wartość trybu jest bezpiecznie zamieniana
    na motyw jasny.
    """

    normalized_mode: ThemeMode = (
        "dark" if mode == "dark" else "light"
    )

    colors = _base_colors(normalized_mode)

    if normalized_mode == "dark":
        palette = _build_dark_palette(colors)
    else:
        palette = _build_light_palette(colors)

    return DashboardTheme(
        mode=normalized_mode,
        palette=palette,
        fonts=DashboardFonts(),
        spacing=DashboardSpacing(),
        layout=DashboardLayout(),
        status=_build_status_colors(palette),
        badges=_build_badges(palette),
        cards=_build_cards(palette),
    )


LIGHT_DASHBOARD_THEME = get_dashboard_theme("light")
DARK_DASHBOARD_THEME = get_dashboard_theme("dark")
