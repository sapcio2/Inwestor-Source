"""
Ocena ryzyka portfela.
"""

from app.database.db import connect
from app.services.risk import analyze

from .base_rule import BaseRule, RuleResult


class RiskRule(BaseRule):

    name = "Risk"

    def evaluate(self):

        result = RuleResult()

        connection = connect()

        try:
            risk = analyze(connection)
        finally:
            connection.close()

        score = risk.get("score", 0)

        if score >= 90:
            result.score += 15
            result.reasons.append(
                f"Portfel ma bardzo dobry wynik ryzyka ({score}/100)."
            )

        elif score >= 75:
            result.score += 5
            result.reasons.append(
                f"Ryzyko portfela jest pod kontrolą ({score}/100)."
            )

        elif score >= 50:
            result.score -= 10
            result.warnings.append(
                f"Ryzyko portfela rośnie ({score}/100)."
            )

        else:
            result.score -= 25
            result.warnings.append(
                f"Wysokie ryzyko portfela ({score}/100)."
            )

        for warning in risk.get("warnings", [])[:3]:
            result.warnings.append(warning)

        return result
