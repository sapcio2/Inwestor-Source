"""
Decision Service
================

Warstwa dostępu do istniejącego planera decyzji.

Serwis nie tworzy własnej logiki inwestycyjnej.
Pobiera dane z app.decision.action_planner
i przygotowuje prostą listę dla interfejsu.
"""

from dataclasses import dataclass

from app.database.db import connect
from app.decision.action_planner import build_action_plan


@dataclass
class DashboardDecision:
    """Pojedyncza decyzja prezentowana na dashboardzie."""

    ticker: str
    company_name: str
    action: str
    reason: str
    score: int
    confidence: int


class DecisionService:
    """Udostępnia najważniejsze decyzje dla dashboardu."""

    def get_decisions(
        self,
        limit: int = 5,
    ) -> list[DashboardDecision]:
        """Zwraca najważniejsze decyzje inwestycyjne."""

        connection = connect()

        try:
            plan = build_action_plan(connection)
            positions = plan.get("positions", [])

            decisions = [
                DashboardDecision(
                    ticker=str(row.get("ticker", "")),
                    company_name=str(
                        row.get("company_name")
                        or row.get("ticker", "")
                    ),
                    action=str(
                        row.get("decision", "WERYFIKUJ")
                    ),
                    reason=self._build_reason(row),
                    score=int(row.get("total_score", 0)),
                    confidence=int(
                        row.get("confidence", 0)
                    ),
                )
                for row in positions
            ]

            decisions.sort(
                key=lambda item: (
                    self._action_priority(item.action),
                    item.score,
                    item.confidence,
                ),
                reverse=True,
            )

            return decisions[:limit]
        finally:
            connection.close()

    @staticmethod
    def _build_reason(row: dict) -> str:
        """Buduje krótki opis powodu decyzji."""

        warnings = row.get("warnings") or []

        if warnings:
            return str(warnings[0])

        watch_signal = row.get("watch_signal")

        if watch_signal:
            return f"Sygnał: {watch_signal}"

        return "Utrzymuj plan i obserwuj zmianę oceny."

    @staticmethod
    def _action_priority(action: str) -> int:
        """Nadaje kolejność ważności decyzjom."""

        priorities = {
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": 5,
            "NIE ZWIĘKSZAJ": 4,
            "DOKUPUJ ZGODNIE Z PLANEM": 3,
            "OBSERWUJ": 2,
            "TRZYMAJ": 1,
        }

        return priorities.get(action, 0)


decision_service = DecisionService()
