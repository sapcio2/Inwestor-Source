"""
Ocena decyzji inwestycyjnych wygenerowanych dla portfela.
"""

from app.core.services.decision_service import decision_service

from .base_rule import BaseRule, RuleResult


class DecisionRule(BaseRule):
    """Ocenia najważniejsze decyzje dotyczące pozycji w portfelu."""

    name = "Decisions"

    def evaluate(self):
        result = RuleResult()

        decisions = decision_service.get_decisions(limit=10)

        if not decisions:
            result.warnings.append(
                "Brak aktualnych decyzji inwestycyjnych."
            )
            return result

        reductions = [
            decision
            for decision in decisions
            if decision.action == "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ"
        ]

        blocked = [
            decision
            for decision in decisions
            if decision.action == "NIE ZWIĘKSZAJ"
        ]

        purchases = [
            decision
            for decision in decisions
            if decision.action == "DOKUPUJ ZGODNIE Z PLANEM"
        ]

        if reductions:
            result.score -= 20

            tickers = ", ".join(
                decision.ticker
                for decision in reductions[:3]
            )

            result.warnings.append(
                f"Rozważ częściową redukcję pozycji: {tickers}."
            )

        if blocked:
            result.score -= 10

            tickers = ", ".join(
                decision.ticker
                for decision in blocked[:3]
            )

            result.warnings.append(
                f"Nie zwiększaj obecnie pozycji: {tickers}."
            )

        if purchases:
            result.score += 12

            strongest = max(
                purchases,
                key=lambda decision: (
                    decision.score,
                    decision.confidence,
                ),
            )

            result.reasons.append(
                (
                    f"Najwyżej oceniona możliwość dokupienia: "
                    f"{strongest.ticker} "
                    f"({strongest.score} pkt, "
                    f"pewność {strongest.confidence}%)."
                )
            )

        if not reductions and not blocked and not purchases:
            result.score += 3
            result.reasons.append(
                "Decyzje dla portfela nie wymagają pilnej reakcji."
            )

        return result
