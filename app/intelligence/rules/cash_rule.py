"""
Ocena dostępnej gotówki.
"""

from app.core.services.portfolio_service import portfolio_service

from .base_rule import BaseRule
from .base_rule import RuleResult


class CashRule(BaseRule):

    name = "Cash"

    def evaluate(self):

        summary = portfolio_service.get_summary()

        result = RuleResult()

        cash = summary.available_cash

        if cash <= 0:
            result.score -= 30
            result.warnings.append(
                "Brak wolnej gotówki."
            )

        elif cash < 5000:
            result.score -= 10
            result.reasons.append(
                "Niewielka ilość wolnej gotówki."
            )

        elif cash < 20000:
            result.score += 10
            result.reasons.append(
                "Posiadasz gotówkę na okazje."
            )

        else:
            result.score += 20
            result.reasons.append(
                "Duża ilość wolnej gotówki."
            )

        return result
