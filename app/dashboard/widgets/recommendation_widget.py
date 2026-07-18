from tkinter import ttk

from app.core.services.recommendation_service import recommendation_service
from app.dashboard.formatters import format_pln


class RecommendationWidget(ttk.LabelFrame):
    """Prezentuje kompaktową rekomendację dnia na dashboardzie."""

    def __init__(self, parent):
        super().__init__(
            parent,
            text="🤖 REKOMENDACJA DNIA",
            padding=(18, 12),
        )

        self.columnconfigure(0, weight=1)

        self.title_label = ttk.Label(
            self,
            font=("Segoe UI", 11, "bold"),
            anchor="w",
            justify="left",
        )
        self.title_label.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )

        self.cash_label = ttk.Label(
            self,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        )
        self.cash_label.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def _update_wraplength(self, event):
        """Dopasowuje tekst do szerokości panelu."""

        text_width = max(event.width - 42, 180)

        self.title_label.configure(
            wraplength=text_width,
        )

        self.cash_label.configure(
            wraplength=text_width,
        )

    def refresh(self):
        """Odświeża rekomendację dnia."""

        recommendation = recommendation_service.get_recommendation()

        level_styles = {
            "OK": ("✓", "#0A8F3D"),
            "INFO": ("ℹ", "#1565C0"),
            "WARNING": ("⚠", "#B26A00"),
            "CRITICAL": ("⛔", "#C62828"),
        }

        icon, color = level_styles.get(
            recommendation.level,
            ("ℹ", "#1565C0"),
        )

        self.title_label.configure(
            text=f"{icon}  {recommendation.title}",
            foreground=color,
        )

        available = format_pln(
            recommendation.cash_available,
            decimals=2,
        )
        reserved = format_pln(
            recommendation.cash_reserved,
            decimals=2,
        )
        total = format_pln(
            recommendation.cash_total,
            decimals=2,
        )

        self.cash_label.configure(
            text=(
                f"Dostępne:     {available}\n"
                f"Zablokowane:  {reserved}\n"
                f"────────────────────\n"
                f"Saldo:        {total}"
            ),
        )
