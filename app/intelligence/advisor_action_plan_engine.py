"""
Action Plan Intelligence
========================

RC1.3.0e.2b:
- deterministyczny plan 2–4 kroków dla decyzji transakcyjnej,
- reguły zależne od statusu Transaction Sizing,
- logika niezależna od GUI i backendu.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class AdvisorActionStep:
    order: int
    title: str
    detail: str
    status: str = "PENDING"


@dataclass(frozen=True, slots=True)
class AdvisorActionPlan:
    status: str
    headline: str
    steps: tuple[AdvisorActionStep, ...]


class AdvisorActionPlanEngine:
    """Buduje krótki i praktyczny plan działania."""

    def build(
        self,
        *,
        transaction_sizing: Any | None,
        market_context: Any | None = None,
    ) -> AdvisorActionPlan | None:
        if transaction_sizing is None:
            return None

        status = str(
            self._read(
                transaction_sizing,
                "status",
                default="INSUFFICIENT_DATA",
            )
            or "INSUFFICIENT_DATA"
        ).upper()

        builders = {
            "READY": self._ready,
            "REDUCED": self._reduced,
            "WATCH": self._watch,
            "BLOCKED": self._blocked,
            "INSUFFICIENT_DATA": self._insufficient,
        }
        builder = builders.get(status, self._insufficient)
        steps = builder(transaction_sizing, market_context)

        return AdvisorActionPlan(
            status=status,
            headline=self._headline(status),
            steps=tuple(
                AdvisorActionStep(
                    order=index,
                    title=title,
                    detail=detail,
                )
                for index, (title, detail) in enumerate(steps, start=1)
            ),
        )

    def _ready(self, sizing: Any, market_context: Any) -> list[tuple[str, str]]:
        quantity = self._int(
            self._read(sizing, "suggested_quantity", default=0)
        )
        amount = self._float(
            self._read(sizing, "suggested_amount", default=0.0)
        )
        return [
            (
                "Zrealizuj pierwszą transzę",
                f"Kup maksymalnie {quantity} szt. za około {amount:.2f} PLN.",
            ),
            (
                "Nie zwiększaj transzy",
                "Pozostań przy wielkości wyliczonej przez Transaction Sizing.",
            ),
            (
                "Sprawdź portfel po zakupie",
                "Zweryfikuj udział pozycji i pozostały poziom gotówki.",
            ),
        ]

    def _reduced(self, sizing: Any, market_context: Any) -> list[tuple[str, str]]:
        quantity = self._int(
            self._read(sizing, "suggested_quantity", default=0)
        )
        amount = self._float(
            self._read(sizing, "suggested_amount", default=0.0)
        )
        return [
            (
                "Kup tylko zmniejszoną transzę",
                f"Limit wynosi {quantity} szt. za około {amount:.2f} PLN.",
            ),
            (
                "Nie uzupełniaj do standardowej wielkości",
                "Ograniczenie wynika z bieżących warunków ryzyka i rynku.",
            ),
            (
                "Ponownie oceń przed kolejną transzą",
                "Odśwież Market Regime, gotówkę i udział pozycji.",
            ),
        ]

    def _watch(self, sizing: Any, market_context: Any) -> list[tuple[str, str]]:
        missing = self._float(
            self._read(
                sizing,
                "missing_cash_to_start_purchase",
                default=0.0,
            )
        )
        buffer_amount = self._float(
            self._read(
                sizing,
                "required_cash_buffer_amount",
                default=0.0,
            )
        )
        steps = [
            (
                "Wstrzymaj nowy zakup",
                "Nie otwieraj pozycji przy obecnym poziomie wolnej gotówki.",
            ),
            (
                "Odbuduj bufor gotówki",
                (
                    f"Do rozpoczęcia zakupu brakuje około {missing:.2f} PLN."
                    if missing > 0
                    else "Zwiększ wolną gotówkę ponad wymagany bufor."
                ),
            ),
        ]
        if buffer_amount > 0:
            steps.append(
                (
                    "Utrzymuj minimalny bufor",
                    f"Docelowa kwota bufora wynosi {buffer_amount:.2f} PLN.",
                )
            )
        steps.append(
            (
                "Wróć do analizy",
                "Sprawdź rekomendację po zmianie gotówki lub reżimu rynku.",
            )
        )
        return steps

    def _blocked(self, sizing: Any, market_context: Any) -> list[tuple[str, str]]:
        reason = str(
            self._read(sizing, "blocking_reason", default="")
            or "Aktywny warunek bezpieczeństwa blokuje zakup."
        )
        return [
            (
                "Nie realizuj transakcji",
                "Blokada ma pierwszeństwo przed oceną okazji.",
            ),
            (
                "Usuń aktywny bloker",
                reason,
            ),
            (
                "Wykonaj ponowną ocenę",
                "Po usunięciu blokady odśwież dane i plan transakcji.",
            ),
        ]

    def _insufficient(
        self,
        sizing: Any,
        market_context: Any,
    ) -> list[tuple[str, str]]:
        return [
            (
                "Nie podejmuj decyzji",
                "Aktualny zestaw danych nie pozwala wiarygodnie wyliczyć transakcji.",
            ),
            (
                "Uzupełnij dane",
                "Sprawdź cenę instrumentu, wartość portfela i wolną gotówkę.",
            ),
            (
                "Odśwież analizę",
                "Uruchom AI Advisor ponownie po aktualizacji danych.",
            ),
        ]

    @staticmethod
    def _headline(status: str) -> str:
        return {
            "READY": "Plan realizacji zakupu",
            "REDUCED": "Plan zakupu zmniejszonej transzy",
            "WATCH": "Plan oczekiwania",
            "BLOCKED": "Plan usunięcia blokady",
            "INSUFFICIENT_DATA": "Plan uzupełnienia danych",
        }.get(status, "Plan działania")

    @staticmethod
    def _read(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(name, default)
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        return default

    @staticmethod
    def _float(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _int(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0


advisor_action_plan_engine = AdvisorActionPlanEngine()
