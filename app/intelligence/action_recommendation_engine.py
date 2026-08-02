"""
Action Recommendation Engine
============================

Warstwa kompozycji planu działania dla AI Decision Center.

Silnik nie powiela obliczeń PurchaseService, WatchlistService ani
Portfolio Intelligence. Łączy ich gotowe wyniki w jeden stabilny,
typowany model rekomendacji wykonawczej.

RC1.2.0b.4a:
- brak zmian w API i frontendzie,
- brak automatycznego tworzenia zleceń,
- brak wymyślania brakujących poziomów cenowych,
- pełna możliwość wstrzykiwania zależności w testach.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class ActionRecommendation:
    """Gotowy, bezpieczny plan działania dla jednego instrumentu."""

    ticker: str
    action: str
    status: str

    suggested_quantity: int
    estimated_cost: float

    entry_from: float | None
    entry_to: float | None
    max_entry: float | None

    stop_loss: float | None
    take_profit: float | None

    buy_strength: int
    confidence: int
    risk: str
    priority: int

    reasons: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)


class ActionRecommendationEngine:
    """
    Komponuje rekomendację z gotowych danych istniejących serwisów.

    Wymagane zależności:
    - purchase_service_instance.get_purchase_plan(...)
    - watchlist_service_instance.get_item(ticker)

    Opcjonalne dane:
    - ranking (PortfolioRanking),
    - daily_recommendation (DailyRecommendation),
    - positions i summary przekazywane dalej do PurchaseService.
    """

    def __init__(
        self,
        *,
        purchase_service_instance: Any,
        watchlist_service_instance: Any,
    ) -> None:
        self.purchase_service = purchase_service_instance
        self.watchlist_service = watchlist_service_instance

    def build(
        self,
        ticker: str,
        *,
        summary: Any | None = None,
        positions: Iterable[Any] | None = None,
        ranking: Any | None = None,
        daily_recommendation: Any | None = None,
        purchase_plan: Any | None = None,
    ) -> ActionRecommendation:
        """Buduje plan działania dla wskazanego tickera."""

        normalized_ticker = self._normalize_ticker(ticker)
        if not normalized_ticker:
            raise ValueError("Ticker nie może być pusty.")

        if purchase_plan is None:
            purchase_plan = self.purchase_service.get_purchase_plan(
                summary=summary,
                positions=positions,
                ranking=ranking,
            )

        purchase = self._find_purchase_recommendation(
            purchase_plan,
            normalized_ticker,
        )
        watch = self.watchlist_service.get_item(
            normalized_ticker
        )
        insight = self._find_insight(
            ranking,
            normalized_ticker,
        )

        quantity = self._int(
            self._read(
                purchase,
                "quantity",
                "shares",
                default=0,
            )
        )
        estimated_cost = self._float(
            self._read(
                purchase,
                "amount_pln",
                "amount",
                default=0.0,
            )
        )

        buy1 = self._positive_or_none(
            self._read(watch, "buy1", default=None)
        )
        buy2 = self._positive_or_none(
            self._read(watch, "buy2", default=None)
        )
        buy3 = self._positive_or_none(
            self._read(watch, "buy3", default=None)
        )
        stop_loss = self._positive_or_none(
            self._read(watch, "stop_loss", default=None)
        )
        take_profit = self._positive_or_none(
            self._read(watch, "take_profit", default=None)
        )

        entry_from, entry_to, max_entry = self._entry_range(
            buy1=buy1,
            buy2=buy2,
            buy3=buy3,
        )

        buy_strength = self._clamp_score(
            self._read(
                purchase,
                "buy_strength",
                default=self._read(
                    insight,
                    "buy_strength",
                    default=0,
                ),
            )
        )
        confidence = self._clamp_score(
            self._read(
                insight,
                "confidence",
                default=self._read(
                    daily_recommendation,
                    "confidence",
                    default=0,
                ),
            )
        )
        risk = str(
            self._read(
                purchase,
                "risk",
                default=self._read(
                    insight,
                    "risk",
                    default="UNKNOWN",
                ),
            )
            or "UNKNOWN"
        ).strip().upper()

        action = self._normalize_action(
            self._read(
                purchase,
                "action",
                "recommendation",
                default="OBSERWUJ",
            )
        )

        reasons = self._unique_strings(
            [
                *self._items(
                    self._read(purchase, "reasons", default=[])
                ),
                *self._items(
                    self._read(insight, "reasons", default=[])
                ),
            ]
        )
        warnings = list(
            self._unique_strings(
                [
                    *self._items(
                        self._read(
                            purchase,
                            "warnings",
                            default=[],
                        )
                    ),
                    *self._items(
                        self._read(
                            insight,
                            "warnings",
                            default=[],
                        )
                    ),
                ]
            )
        )

        if purchase is None:
            warnings.append(
                "Brak rekomendacji zakupu z PurchaseService."
            )
        if watch is None:
            warnings.append(
                "Brak instrumentu na Watchliście."
            )
        if quantity <= 0:
            warnings.append(
                "Brak sugerowanej liczby akcji."
            )
        if entry_from is None or entry_to is None:
            warnings.append(
                "Brak pełnej strefy wejścia Buy1-Buy3."
            )
        if stop_loss is None:
            warnings.append(
                "Brak poziomu stop loss."
            )
        if take_profit is None:
            warnings.append(
                "Brak poziomu take profit."
            )

        status = self._build_status(
            action=action,
            quantity=quantity,
            entry_from=entry_from,
            entry_to=entry_to,
            warnings=warnings,
        )

        priority = self._build_priority(
            status=status,
            buy_strength=buy_strength,
            confidence=confidence,
        )

        return ActionRecommendation(
            ticker=normalized_ticker,
            action=action,
            status=status,
            suggested_quantity=max(0, quantity),
            estimated_cost=max(0.0, estimated_cost),
            entry_from=entry_from,
            entry_to=entry_to,
            max_entry=max_entry,
            stop_loss=stop_loss,
            take_profit=take_profit,
            buy_strength=buy_strength,
            confidence=confidence,
            risk=risk or "UNKNOWN",
            priority=priority,
            reasons=reasons,
            warnings=tuple(self._unique_strings(warnings)),
        )

    @classmethod
    def _find_purchase_recommendation(
        cls,
        purchase_plan: Any,
        ticker: str,
    ) -> Any | None:
        recommendations = cls._items(
            cls._read(
                purchase_plan,
                "recommendations",
                default=[],
            )
        )
        for recommendation in recommendations:
            if cls._normalize_ticker(
                cls._read(
                    recommendation,
                    "ticker",
                    default="",
                )
            ) == ticker:
                return recommendation
        return None

    @classmethod
    def _find_insight(
        cls,
        ranking: Any,
        ticker: str,
    ) -> Any | None:
        insights = cls._items(
            cls._read(ranking, "insights", default=[])
        )
        for insight in insights:
            if cls._normalize_ticker(
                cls._read(insight, "ticker", default="")
            ) == ticker:
                return insight
        return None

    @staticmethod
    def _entry_range(
        *,
        buy1: float | None,
        buy2: float | None,
        buy3: float | None,
    ) -> tuple[float | None, float | None, float | None]:
        levels = sorted(
            {
                value
                for value in (buy1, buy2, buy3)
                if value is not None and value > 0
            }
        )
        if not levels:
            return None, None, None

        entry_from = levels[0]
        entry_to = levels[-1]
        max_entry = buy1 if buy1 is not None else entry_to

        return entry_from, entry_to, max_entry

    @staticmethod
    def _build_status(
        *,
        action: str,
        quantity: int,
        entry_from: float | None,
        entry_to: float | None,
        warnings: list[str],
    ) -> str:
        blocked_actions = {
            "NIE ZWIĘKSZAJ",
            "SPRZEDAJ",
            "REDUKUJ",
        }
        if action in blocked_actions:
            return "BLOCKED"

        if (
            quantity > 0
            and entry_from is not None
            and entry_to is not None
        ):
            return "READY"

        if warnings:
            return "INCOMPLETE"

        return "WATCH"

    @staticmethod
    def _build_priority(
        *,
        status: str,
        buy_strength: int,
        confidence: int,
    ) -> int:
        # Zablokowany plan nie może odzyskiwać priorytetu dzięki
        # wysokiemu buy_strength albo confidence. Najpierw trzeba
        # usunąć przyczynę blokady.
        if status == "BLOCKED":
            return 0

        base = {
            "READY": 90,
            "WATCH": 60,
            "INCOMPLETE": 30,
        }.get(status, 0)

        quality = round(
            (
                max(0, min(buy_strength, 100))
                + max(0, min(confidence, 100))
            )
            / 20
        )
        return max(0, min(100, base + quality))

    @staticmethod
    def _normalize_action(value: Any) -> str:
        text = str(value or "OBSERWUJ").strip().upper()
        aliases = {
            "BUY": "KUP",
            "DOKUP": "KUP",
            "DOKUPUJ ZGODNIE Z PLANEM": "KUP",
            "KUP W TRANSZACH": "KUP",
            "USTAW LIMIT": "KUP",
            "WAIT": "OBSERWUJ",
            "WATCH": "OBSERWUJ",
            "HOLD": "TRZYMAJ",
            "SELL": "SPRZEDAJ",
            "REDUCE": "REDUKUJ",
        }
        return aliases.get(text, text or "OBSERWUJ")

    @staticmethod
    def _normalize_ticker(value: Any) -> str:
        return str(value or "").strip().upper()

    @staticmethod
    def _read(
        value: Any,
        *names: str,
        default: Any = None,
    ) -> Any:
        for name in names:
            if isinstance(value, dict) and name in value:
                return value[name]
            if value is not None and hasattr(value, name):
                return getattr(value, name)
        return default

    @staticmethod
    def _items(value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, tuple):
            return list(value)
        if isinstance(value, (str, bytes, dict)):
            return []
        try:
            return list(value)
        except TypeError:
            return []

    @staticmethod
    def _float(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _positive_or_none(cls, value: Any) -> float | None:
        normalized = cls._float(value)
        return normalized if normalized > 0 else None

    @staticmethod
    def _int(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _clamp_score(cls, value: Any) -> int:
        return max(0, min(100, cls._int(value)))

    @staticmethod
    def _unique_strings(values: Iterable[Any]) -> tuple[str, ...]:
        seen: set[str] = set()
        result: list[str] = []

        for value in values:
            text = str(value or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            result.append(text)

        return tuple(result)
