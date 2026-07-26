"""
Decision Panel Style
====================

Centralne definicje wyglądu AI Command Center.

RC1.30.0b.2c:
- jedno źródło stylów dla CentralDecisionPanel,
- brak logiki biznesowej,
- brak zależności od Tkinter.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DecisionPanelStyle:
    """Zestaw kolorów dla jednego stanu panelu."""

    foreground: str
    background: str
    score_color: str
    priority_background: str
    priority_foreground: str


class DecisionPanelStyles:
    """Fabryka stylów panelu AI."""

    def __init__(self, status_colors, cards):
        self._styles = {
            "ok": DecisionPanelStyle(
                foreground=status_colors.ok_fg,
                background=status_colors.ok_bg,
                score_color=status_colors.ok_fg,
                priority_background=cards.action_bg,
                priority_foreground=cards.action_fg,
            ),
            "attention": DecisionPanelStyle(
                foreground=status_colors.attention_fg,
                background=status_colors.attention_bg,
                score_color=status_colors.attention_fg,
                priority_background=cards.important_bg,
                priority_foreground=cards.important_fg,
            ),
            "critical": DecisionPanelStyle(
                foreground=status_colors.critical_fg,
                background=status_colors.critical_bg,
                score_color=status_colors.critical_fg,
                priority_background=cards.critical_bg,
                priority_foreground=cards.critical_fg,
            ),
            "info": DecisionPanelStyle(
                foreground=status_colors.info_fg,
                background=status_colors.info_bg,
                score_color=status_colors.info_fg,
                priority_background=cards.assistant_bg,
                priority_foreground=cards.assistant_fg,
            ),
        }

    def get(self, key: str) -> DecisionPanelStyle:
        return self._styles.get(
            key,
            self._styles["info"],
        )
