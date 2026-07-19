"""
Central Decision Engine
=======================

Główny silnik decyzyjny Inwestora 4.0.
"""

from dataclasses import dataclass, field

from app.intelligence.rules.cash_rule import CashRule
from app.intelligence.rules.decision_rule import DecisionRule
from app.intelligence.rules.events_rule import EventsRule
from app.intelligence.rules.orders_rule import OrdersRule
from app.intelligence.rules.risk_rule import RiskRule


@dataclass(slots=True)
class DailyRecommendation:
    level: str
    score: int
    title: str
    summary: str
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    next_action: str = ""


class CentralDecisionEngine:
    """Łączy wyniki niezależnych reguł decyzyjnych."""

    def __init__(self):
        self.rules = [
            CashRule(),
            RiskRule(),
            EventsRule(),
            OrdersRule(),
            DecisionRule(),
        ]

    def build(self) -> DailyRecommendation:
        score = 50
        reasons = []
        warnings = []

        for rule in self.rules:
            result = rule.evaluate()

            score += result.score
            reasons.extend(result.reasons)
            warnings.extend(result.warnings)

        score = max(0, min(score, 100))

        if score >= 75:
            level = "BUY"
            title = "Można aktywnie inwestować."
        elif score >= 50:
            level = "WAIT"
            title = "Poczekaj na najlepszą okazję."
        else:
            level = "STOP"
            title = "Nie zwiększaj ekspozycji."

        if warnings:
            summary = warnings[0]
        elif reasons:
            summary = reasons[0]
        else:
            summary = "Brak wystarczających danych do oceny."

        return DailyRecommendation(
            level=level,
            score=score,
            title=title,
            summary=summary,
            reasons=reasons,
            warnings=warnings,
            next_action="Sprawdź Centrum Decyzji.",
        )


central_decision_engine = CentralDecisionEngine()
