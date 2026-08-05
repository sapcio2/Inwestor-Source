"""
Advisor Explainability Engine
=============================

RC1.3.0e.3:
- tłumaczy techniczne wyniki silników na język inwestora,
- porządkuje argumenty według wpływu,
- oddziela argumenty wspierające decyzję od powodów ostrożności,
- nie wykonuje nowych obliczeń inwestycyjnych.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class AdvisorExplanationReason:
    order: int
    code: str
    title: str
    detail: str
    impact: int
    tone: str


@dataclass(frozen=True, slots=True)
class AdvisorExplainability:
    headline: str
    primary_reason: str
    positive_reasons: tuple[AdvisorExplanationReason, ...]
    caution_reasons: tuple[AdvisorExplanationReason, ...]


class AdvisorExplainabilityEngine:
    """Buduje krótkie, zrozumiałe uzasadnienie rekomendacji."""

    def build(
        self,
        *,
        primary: Any | None,
        opportunity: Any | None,
        risk: Any | None,
        portfolio_health: Any | None,
        market_context: Any | None,
        transaction_sizing: Any | None,
        advisor_confidence: Any | None,
    ) -> AdvisorExplainability:
        reasons: list[AdvisorExplanationReason] = []

        reasons.extend(
            self._decision_reasons(
                primary=primary,
                opportunity=opportunity,
            )
        )
        reasons.extend(
            self._portfolio_reasons(
                portfolio_health=portfolio_health,
                risk=risk,
            )
        )
        reasons.extend(
            self._market_reasons(market_context=market_context)
        )
        reasons.extend(
            self._transaction_reasons(
                transaction_sizing=transaction_sizing,
            )
        )
        reasons.extend(
            self._data_quality_reasons(
                market_context=market_context,
            )
        )

        positive = self._rank(
            reason for reason in reasons if reason.tone == "POSITIVE"
        )
        caution = self._rank(
            reason for reason in reasons if reason.tone == "CAUTION"
        )

        primary_reason = (
            positive[0].title
            if positive
            else (
                caution[0].title
                if caution
                else "Brak wystarczających danych do pełnego uzasadnienia."
            )
        )

        status = str(
            self._read(
                transaction_sizing,
                "status",
                default="INSUFFICIENT_DATA",
            )
            or "INSUFFICIENT_DATA"
        ).upper()

        headline = {
            "READY": "Dlaczego zakup jest możliwy?",
            "REDUCED": "Dlaczego transza została zmniejszona?",
            "WATCH": "Dlaczego warto poczekać?",
            "BLOCKED": "Dlaczego zakup jest zablokowany?",
            "INSUFFICIENT_DATA": "Dlaczego decyzja wymaga dodatkowych danych?",
        }.get(status, "Dlaczego AI podjęła taką decyzję?")

        return AdvisorExplainability(
            headline=headline,
            primary_reason=primary_reason,
            positive_reasons=positive,
            caution_reasons=caution,
        )

    def _decision_reasons(
        self,
        *,
        primary: Any | None,
        opportunity: Any | None,
    ) -> list[AdvisorExplanationReason]:
        source = opportunity or primary
        if source is None:
            return []

        ticker = str(
            self._read(source, "affected_ticker", default="")
            or self._read(source, "ticker", default="")
            or "Wybrana spółka"
        )
        confidence = self._int(
            self._read(source, "confidence", default=0)
        )
        priority = self._int(
            self._read(source, "priority", default=0)
        )
        reason = str(
            self._read(source, "reason", default="")
            or self._read(source, "summary", default="")
            or ""
        )

        tone = (
            "POSITIVE"
            if confidence >= 60 and priority >= 60
            else "CAUTION"
        )
        title = (
            f"{ticker} ma dobrze potwierdzony sygnał"
            if tone == "POSITIVE"
            else f"Sygnał dla {ticker} wymaga ostrożności"
        )
        detail = (
            f"Pewność rekomendacji wynosi {confidence}%, "
            f"a priorytet {priority}/100."
        )
        if reason:
            detail = f"{detail} {reason}"

        return [
            self._reason(
                code="DECISION",
                title=title,
                detail=detail,
                impact=max(confidence, priority),
                tone=tone,
            )
        ]

    def _portfolio_reasons(
        self,
        *,
        portfolio_health: Any | None,
        risk: Any | None,
    ) -> list[AdvisorExplanationReason]:
        reasons: list[AdvisorExplanationReason] = []
        if portfolio_health is not None:
            score = self._int(
                self._read(
                    portfolio_health,
                    "overall_score",
                    default=0,
                )
            )
            risk_level = str(
                self._read(
                    portfolio_health,
                    "risk_level",
                    default="UNKNOWN",
                )
                or "UNKNOWN"
            ).upper()

            if score >= 80 and risk_level != "HIGH":
                reasons.append(
                    self._reason(
                        code="PORTFOLIO_HEALTH",
                        title=(
                            f"Portfel ma bardzo dobrą kondycję "
                            f"({score}/100)"
                        ),
                        detail=(
                            f"Ogólne ryzyko portfela jest ocenione jako "
                            f"{risk_level}."
                        ),
                        impact=score,
                        tone="POSITIVE",
                    )
                )
            elif score >= 60:
                reasons.append(
                    self._reason(
                        code="PORTFOLIO_HEALTH",
                        title=(
                            f"Kondycja portfela jest umiarkowanie dobra "
                            f"({score}/100)"
                        ),
                        detail=(
                            "Nowe decyzje nadal wymagają kontroli "
                            "koncentracji i gotówki."
                        ),
                        impact=score,
                        tone="POSITIVE",
                    )
                )
            else:
                reasons.append(
                    self._reason(
                        code="PORTFOLIO_HEALTH",
                        title=(
                            f"Kondycja portfela wymaga poprawy "
                            f"({score}/100)"
                        ),
                        detail=(
                            f"Poziom ryzyka portfela: {risk_level}."
                        ),
                        impact=100 - score,
                        tone="CAUTION",
                    )
                )

        if risk is not None:
            title = str(
                self._read(risk, "title", default="")
                or "W portfelu występuje istotne ryzyko."
            )
            summary = str(
                self._read(risk, "summary", default="")
                or self._read(risk, "reason", default="")
                or ""
            )
            priority = self._int(
                self._read(risk, "priority", default=0)
            )
            reasons.append(
                self._reason(
                    code="PORTFOLIO_RISK",
                    title=title,
                    detail=summary,
                    impact=priority,
                    tone="CAUTION",
                )
            )

        return reasons

    def _market_reasons(
        self,
        *,
        market_context: Any | None,
    ) -> list[AdvisorExplanationReason]:
        reasons: list[AdvisorExplanationReason] = []
        regime = self._read(market_context, "regime", default=None)
        if regime is not None:
            name = str(
                self._read(regime, "regime", default="UNKNOWN")
                or "UNKNOWN"
            ).upper()
            confidence = self._int(
                self._read(regime, "confidence", default=0)
            )
            buy_policy = str(
                self._read(regime, "buy_policy", default="")
                or ""
            )

            if name in {
                "STRONG_BULL",
                "HEALTHY_BULL",
                "SIDEWAYS",
                "NARROW_BULL",
            }:
                title = {
                    "STRONG_BULL": (
                        "Silny rynek wzrostowy wspiera realizację planów"
                    ),
                    "HEALTHY_BULL": (
                        "Zdrowy trend wzrostowy sprzyja selektywnym zakupom"
                    ),
                    "SIDEWAYS": (
                        "Rynek boczny pozwala kupować wyłącznie etapami"
                    ),
                    "NARROW_BULL": (
                        "Wzrosty są wąskie, dlatego wybór spółki jest kluczowy"
                    ),
                }[name]
                tone = "POSITIVE" if name != "NARROW_BULL" else "CAUTION"
            else:
                title = (
                    f"Reżim rynku {name} zwiększa potrzebę ostrożności"
                )
                tone = "CAUTION"

            reasons.append(
                self._reason(
                    code="MARKET_REGIME",
                    title=title,
                    detail=(
                        f"Pewność oceny reżimu wynosi {confidence}%."
                        + (f" {buy_policy}" if buy_policy else "")
                    ),
                    impact=confidence,
                    tone=tone,
                )
            )

        breadth = self._read(market_context, "breadth", default=None)
        if breadth is not None:
            state = str(
                self._read(breadth, "state", default="UNKNOWN")
                or "UNKNOWN"
            ).upper()
            confidence = self._int(
                self._read(breadth, "confidence", default=0)
            )
            advancing = self._float(
                self._read(
                    breadth,
                    "advancing_pct",
                    default=0.0,
                )
            )
            above_ma = self._float(
                self._read(
                    breadth,
                    "above_ma_pct",
                    default=0.0,
                )
            )

            if state == "BROAD_STRENGTH":
                reasons.append(
                    self._reason(
                        code="MARKET_BREADTH",
                        title=(
                            "Szeroki rynek potwierdza siłę trendu"
                        ),
                        detail=(
                            f"Rośnie {advancing:.1f}% spółek, a "
                            f"{above_ma:.1f}% jest powyżej średniej."
                        ),
                        impact=confidence,
                        tone="POSITIVE",
                    )
                )
            elif state == "UNKNOWN":
                reasons.append(
                    self._reason(
                        code="MARKET_BREADTH",
                        title=(
                            "Brakuje danych o szerokości rynku"
                        ),
                        detail=(
                            "Dlatego pewność decyzji jest obniżona."
                        ),
                        impact=max(40, 100 - confidence),
                        tone="CAUTION",
                    )
                )
            else:
                reasons.append(
                    self._reason(
                        code="MARKET_BREADTH",
                        title=(
                            f"Szerokość rynku {state} nie daje pełnego "
                            "potwierdzenia"
                        ),
                        detail=(
                            f"Pewność oceny szerokości wynosi "
                            f"{confidence}%."
                        ),
                        impact=max(40, confidence),
                        tone="CAUTION",
                    )
                )

        return reasons

    def _transaction_reasons(
        self,
        *,
        transaction_sizing: Any | None,
    ) -> list[AdvisorExplanationReason]:
        if transaction_sizing is None:
            return []

        status = str(
            self._read(
                transaction_sizing,
                "status",
                default="INSUFFICIENT_DATA",
            )
            or "INSUFFICIENT_DATA"
        ).upper()

        if status in {"READY", "REDUCED"}:
            amount = self._float(
                self._read(
                    transaction_sizing,
                    "suggested_amount",
                    default=0.0,
                )
            )
            quantity = self._int(
                self._read(
                    transaction_sizing,
                    "suggested_quantity",
                    default=0,
                )
            )
            title = (
                "Wielkość transakcji mieści się w limitach"
                if status == "READY"
                else "Bezpieczna jest tylko zmniejszona transza"
            )
            return [
                self._reason(
                    code="TRANSACTION_SIZING",
                    title=title,
                    detail=(
                        f"Sugerowana transakcja: {quantity} szt. "
                        f"za około {amount:.2f} PLN."
                    ),
                    impact=90 if status == "READY" else 75,
                    tone="POSITIVE",
                )
            ]

        blocking = str(
            self._read(
                transaction_sizing,
                "blocking_reason",
                default="",
            )
            or ""
        )
        missing = self._float(
            self._read(
                transaction_sizing,
                "missing_cash_to_start_purchase",
                default=0.0,
            )
        )

        if status == "WATCH":
            detail = blocking or "Warunki transakcji nie są jeszcze spełnione."
            if missing > 0:
                detail = (
                    f"Do rozpoczęcia zakupu z zachowaniem bufora "
                    f"brakuje około {missing:.2f} PLN."
                )
            return [
                self._reason(
                    code="TRANSACTION_SIZING",
                    title="Bufor gotówki nie pozwala teraz kupować",
                    detail=detail,
                    impact=95,
                    tone="CAUTION",
                )
            ]

        if status == "BLOCKED":
            return [
                self._reason(
                    code="TRANSACTION_SIZING",
                    title="Aktywny warunek bezpieczeństwa blokuje zakup",
                    detail=blocking,
                    impact=100,
                    tone="CAUTION",
                )
            ]

        return [
            self._reason(
                code="TRANSACTION_SIZING",
                title="Brakuje danych do wyliczenia bezpiecznej transzy",
                detail=blocking,
                impact=90,
                tone="CAUTION",
            )
        ]

    def _data_quality_reasons(
        self,
        *,
        market_context: Any | None,
    ) -> list[AdvisorExplanationReason]:
        breadth = self._read(market_context, "breadth", default=None)
        state = str(
            self._read(breadth, "state", default="UNKNOWN")
            or "UNKNOWN"
        ).upper()
        if breadth is None or state == "UNKNOWN":
            return [
                self._reason(
                    code="DATA_QUALITY",
                    title="Nie wszystkie dane rynkowe są dostępne",
                    detail=(
                        "Decyzja opiera się na portfelu, reżimie rynku "
                        "i dostępnych danych spółki."
                    ),
                    impact=55,
                    tone="CAUTION",
                )
            ]
        return []

    @staticmethod
    def _rank(
        reasons: Iterable[AdvisorExplanationReason],
    ) -> tuple[AdvisorExplanationReason, ...]:
        ordered = sorted(
            reasons,
            key=lambda reason: (
                -int(reason.impact),
                reason.code,
                reason.title,
            ),
        )
        return tuple(
            AdvisorExplanationReason(
                order=index,
                code=reason.code,
                title=reason.title,
                detail=reason.detail,
                impact=reason.impact,
                tone=reason.tone,
            )
            for index, reason in enumerate(ordered, start=1)
        )

    @staticmethod
    def _reason(
        *,
        code: str,
        title: str,
        detail: str,
        impact: int,
        tone: str,
    ) -> AdvisorExplanationReason:
        return AdvisorExplanationReason(
            order=0,
            code=code,
            title=title,
            detail=detail,
            impact=max(0, min(100, int(impact))),
            tone=tone,
        )

    @staticmethod
    def _read(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(name, default)
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        return default

    @staticmethod
    def _int(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _float(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0


advisor_explainability_engine = AdvisorExplainabilityEngine()
