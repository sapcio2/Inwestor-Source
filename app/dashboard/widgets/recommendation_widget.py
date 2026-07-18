from tkinter import ttk

from app.core.services.recommendation_service import recommendation_service


def format_pln(value: float) -> str:
    """Formatuje kwotę w polskim zapisie."""
    formatted = f"{value:,.2f}"
    formatted = formatted.replace(",", " ").replace(".", ",")
    return f"{formatted} PLN"


class RecommendationWidget(ttk.LabelFrame):
    """Prezentuje rekomendację dnia na dashboardzie."""

    def __init__(self, parent):
        super().__init__(
            parent,
            text="🤖 REKOMENDACJA DNIA",
            padding=18,
        )

        self.columnconfigure(0, weight=1)

        self.title_label = ttk.Label(
            self,
            font=("Segoe UI", 16, "bold"),
            anchor="w",
            wraplength=320,
        )

        self.message_label = ttk.Label(
            self,
            font=("Segoe UI", 11),
            anchor="w",
            justify="left",
            wraplength=320,
        )

        self.separator = ttk.Separator(
            self,
            orient="horizontal",
        )

        self.cash_label = ttk.Label(
            self,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            justify="left",
        )

        self.action_title = ttk.Label(
            self,
            text="Sugerowane działanie",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )

        self.action_label = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
            justify="left",
            wraplength=320,
        )

        self.title_label.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 12),
        )

        self.message_label.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 14),
        )

        self.separator.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 14),
        )

        self.cash_label.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(0, 18),
        )

        self.action_title.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(0, 6),
        )

        self.action_label.grid(
            row=5,
            column=0,
            sticky="ew",
        )
        
        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def _update_wraplength(self, event):
        """Dopasowuje zawijanie tekstu do szerokości panelu."""

        text_width = max(event.width - 42, 180)

        self.title_label.config(
            wraplength=text_width,
        )
        self.message_label.config(
            wraplength=text_width,
        )
        self.action_label.config(
            wraplength=text_width,
        )

    def refresh(self):
        recommendation = recommendation_service.get_recommendation()

        level_styles = {
            "OK": ("✅", "#0A8F3D"),
            "INFO": ("ℹ", "#1565C0"),
            "WARNING": ("⚠", "#B26A00"),
            "CRITICAL": ("⛔", "#C62828"),
        }

        icon, color = level_styles.get(
            recommendation.level,
            ("ℹ", "#1565C0"),
        )

        self.title_label.config(
            text=f"{icon} {recommendation.title}",
            foreground=color,
        )

        self.message_label.config(
            text=recommendation.message,
        )

        self.cash_label.config(
            text=(
                f"Dostępne: {format_pln(recommendation.cash_available)}\n"
                f"Zablokowane: {format_pln(recommendation.cash_reserved)}\n"
                f"Saldo łączne: {format_pln(recommendation.cash_total)}"
            ),
        )

        self.action_label.config(
            text=recommendation.action,
        )
