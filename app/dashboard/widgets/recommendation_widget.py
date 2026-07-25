import tkinter as tk
from tkinter import ttk

from app.core.services.recommendation_level import (
    RecommendationLevel,
)
from app.intelligence.central_decision_engine import (
    central_decision_engine,
)


class RecommendationWidget(ttk.LabelFrame):
    """Prezentuje główną rekomendację Central Decision Engine."""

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
            pady=(0, 6),
        )

        self.score_label = ttk.Label(
            self,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.score_label.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )

        self.summary_label = ttk.Label(
            self,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        )
        self.summary_label.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )

        self.details_label = ttk.Label(
            self,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        )
        self.details_label.grid(
            row=3,
            column=0,
            sticky="ew",
        )

        self.next_action_label = tk.Label(
            self,
            font=("Segoe UI", 9, "bold"),
            anchor="w",
            justify="left",
            padx=8,
            pady=6,
            borderwidth=0,
        )
        self.next_action_label.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(10, 0),
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def _update_wraplength(self, event):
        """Dopasowuje zawijanie tekstu do szerokości panelu."""

        text_width = max(event.width - 42, 180)

        self.title_label.configure(wraplength=text_width)
        self.summary_label.configure(wraplength=text_width)
        self.details_label.configure(wraplength=text_width)
        self.next_action_label.configure(wraplength=text_width)

    def refresh(self):
        """Odświeża rekomendację centralnego silnika."""

        recommendation = central_decision_engine.build()

        level_styles = {
            RecommendationLevel.BUY: {
                "icon": "✓",
                "color": "#0A8F3D",
                "background": "#E8F5E9",
            },
            RecommendationLevel.WAIT: {
                "icon": "⚠",
                "color": "#B26A00",
                "background": "#FFF8E1",
            },
            RecommendationLevel.STOP: {
                "icon": "⛔",
                "color": "#C62828",
                "background": "#FFEBEE",
            },
        }

        style = level_styles.get(
            recommendation.level,
            {
                "icon": "ℹ",
                "color": "#1565C0",
                "background": "#E3F2FD",
            },
        )

        self.title_label.configure(
            text=(
                f"{style['icon']}  "
                f"{recommendation.title}"
            ),
            foreground=style["color"],
        )

        self.score_label.configure(
            text=(
                f"Ocena sytuacji: "
                f"{recommendation.score}/100"
            ),
            foreground=style["color"],
        )

        self.summary_label.configure(
            text=recommendation.summary,
        )

        detail_lines = []

        for reason in recommendation.reasons[:2]:
            detail_lines.append(f"✓ {reason}")

        for warning in recommendation.warnings[:3]:
            detail_lines.append(f"• {warning}")

        if not detail_lines:
            detail_lines.append(
                "Brak dodatkowych informacji."
            )

        self.details_label.configure(
            text="\n".join(detail_lines),
        )

        self.next_action_label.configure(
            text=(
                f"Następny krok: "
                f"{recommendation.next_action}"
            ),
            foreground=style["color"],
            background=style["background"],
        )
