"""
Decision Item Builder
=====================

Wspólny model danych pojedynczej decyzji dla aplikacji desktopowej
i webowego AI Decision Center.

RC1.2.0b.5a scala dane z:
- DashboardDecision,
- PortfolioInsight,
- PortfolioPosition,
- WatchlistItem.

Builder nie wykonuje ponownie analiz. Łączy wyłącznie wyniki już
obliczone przez istniejące serwisy.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class DecisionItem:
    ticker: str
    name: str
    market: str

    recommendation: str
    score: int
    confidence: int
    risk: str
    priority: int

    current_price: float
    fair_value: float | None
    margin_of_safety_pct: float | None
    has_valuation: bool
    fair_value_source: str
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str

    buy_strength: int
    sell_strength: int

    explanation: str
    positive_factors: tuple[str, ...] = field(default_factory=tuple)
    negative_factors: tuple[str, ...] = field(default_factory=tuple)
    next_action: str = ""


class DecisionItemBuilder:
    """Buduje kompletne DecisionItem bez dublowania logiki analitycznej."""

    def __init__(
        self,
        *,
        watchlist_service_instance: Any,
    ) -> None:
        self.watchlist_service = watchlist_service_instance

    def build(
        self,
        *,
        decisions: Iterable[Any] = (),
        ranking: Any | None = None,
        positions: Iterable[Any] = (),
    ) -> tuple[DecisionItem, ...]:
        insights = self._items(
            self._read(ranking, "insights", default=[])
        )
        decision_rows = self._items(decisions)
        position_rows = self._items(positions)

        watchlist_rows = self._safe_watchlist_items()

        insights_by_ticker = self._queues_by_identity(insights)
        positions_by_ticker = self._queues_by_identity(position_rows)
        watch_by_identity, watch_by_ticker = self._watch_maps(
            watchlist_rows
        )

        sources = decision_rows or insights
        result: list[DecisionItem] = []

        for index, source in enumerate(sources, start=1):
            ticker = self._ticker(source)
            if not ticker:
                continue

            market_hint = self._market(source)
            position = self._take_best(
                positions_by_ticker,
                ticker=ticker,
                market=market_hint,
            )
            insight = self._take_best(
                insights_by_ticker,
                ticker=ticker,
                market=market_hint,
            )

            market = (
                market_hint
                or self._market(position)
                or self._market(insight)
            )
            watch = self._find_watch(
                watch_by_identity,
                watch_by_ticker,
                ticker=ticker,
                market=market,
            )

            name = self._text(
                self._first(
                    source,
                    position,
                    watch,
                    insight,
                    names=("name", "company_name"),
                    default=ticker,
                )
            ) or ticker
            market = (
                market
                or self._market(watch)
                or "UNKNOWN"
            )

            current_price = self._positive(
                self._first(
                    source,
                    position,
                    watch,
                    insight,
                    names=(
                        "current_price",
                        "price",
                        "market_price",
                    ),
                    default=0.0,
                )
            )
            fair_value = self._optional_positive(
                self._first(
                    source,
                    watch,
                    insight,
                    names=("fair_value",),
                    default=None,
                )
            )
            has_valuation = fair_value is not None
            margin = self._optional_number(
                self._first(
                    source,
                    watch,
                    insight,
                    names=(
                        "margin_of_safety_pct",
                        "margin",
                        "upside_pct",
                    ),
                    default=None,
                )
            )
            if (
                margin is None
                and current_price > 0.0
                and fair_value is not None
            ):
                margin = (
                    fair_value / current_price - 1.0
                ) * 100.0

            fair_value_source = self._text(
                self._first(
                    source,
                    watch,
                    insight,
                    names=("fair_value_source",),
                    default="",
                )
            ).upper()
            valuation_confidence = self._optional_integer(
                self._first(
                    source,
                    watch,
                    insight,
                    names=("valuation_confidence",),
                    default=None,
                )
            )
            valuation_rating = self._text(
                self._first(
                    source,
                    watch,
                    insight,
                    names=("valuation_rating",),
                    default="",
                )
            )
            valuation_created_at = self._text(
                self._first(
                    source,
                    watch,
                    insight,
                    names=("valuation_created_at",),
                    default="",
                )
            )

            positive = self._unique_strings(
                [
                    *self._strings(
                        self._first(
                            source,
                            names=(
                                "positive_factors",
                                "reasons",
                                "strengths",
                            ),
                            default=[],
                        )
                    ),
                    *self._strings(
                        self._first(
                            insight,
                            names=("reasons",),
                            default=[],
                        )
                    ),
                ]
            )
            negative = self._unique_strings(
                [
                    *self._strings(
                        self._first(
                            source,
                            names=(
                                "negative_factors",
                                "warnings",
                                "weaknesses",
                            ),
                            default=[],
                        )
                    ),
                    *self._strings(
                        self._first(
                            insight,
                            names=("warnings",),
                            default=[],
                        )
                    ),
                ]
            )

            explanation = self._text(
                self._first(
                    source,
                    names=(
                        "explanation",
                        "summary",
                        "reason",
                    ),
                    default="",
                )
            )
            if not explanation and positive:
                explanation = positive[0]

            result.append(
                DecisionItem(
                    ticker=ticker,
                    name=name,
                    market=market,
                    recommendation=self._recommendation(
                        source,
                        insight,
                    ),
                    score=self._score(
                        self._first(
                            source,
                            insight,
                            names=("score",),
                            default=0,
                        )
                    ),
                    confidence=self._score(
                        self._first(
                            source,
                            insight,
                            names=("confidence",),
                            default=0,
                        )
                    ),
                    risk=self._risk(
                        self._first(
                            source,
                            insight,
                            names=("risk",),
                            default="UNKNOWN",
                        )
                    ),
                    priority=self._integer(
                        self._first(
                            source,
                            names=("priority",),
                            default=index,
                        )
                    ) or index,
                    current_price=current_price,
                    fair_value=fair_value,
                    margin_of_safety_pct=margin,
                    has_valuation=has_valuation,
                    fair_value_source=fair_value_source,
                    valuation_confidence=valuation_confidence,
                    valuation_rating=valuation_rating,
                    valuation_created_at=valuation_created_at,
                    buy_strength=self._score(
                        self._first(
                            source,
                            insight,
                            names=("buy_strength",),
                            default=0,
                        )
                    ),
                    sell_strength=self._score(
                        self._first(
                            source,
                            insight,
                            names=("sell_strength",),
                            default=0,
                        )
                    ),
                    explanation=explanation,
                    positive_factors=positive,
                    negative_factors=negative,
                    next_action=self._text(
                        self._first(
                            source,
                            names=("next_action", "action"),
                            default="",
                        )
                    ),
                )
            )

        return tuple(result)

    def _safe_watchlist_items(self) -> list[Any]:
        try:
            return self._items(
                self.watchlist_service.get_items(
                    enabled_only=False,
                )
            )
        except Exception:
            return []

    @classmethod
    def _queues_by_identity(
        cls,
        values: Iterable[Any],
    ) -> dict[str, deque[Any]]:
        result: dict[str, deque[Any]] = defaultdict(deque)
        for value in values:
            ticker = cls._ticker(value)
            if ticker:
                result[ticker].append(value)
        return result

    @classmethod
    def _take_best(
        cls,
        queues: dict[str, deque[Any]],
        *,
        ticker: str,
        market: str,
    ) -> Any | None:
        queue = queues.get(ticker)
        if not queue:
            return None

        if market:
            for index, value in enumerate(queue):
                if cls._market(value) == market:
                    selected = value
                    del queue[index]
                    return selected

        return queue.popleft()

    @classmethod
    def _watch_maps(
        cls,
        values: Iterable[Any],
    ) -> tuple[dict[tuple[str, str], Any], dict[str, Any]]:
        by_identity: dict[tuple[str, str], Any] = {}
        by_ticker: dict[str, Any] = {}

        for value in values:
            ticker = cls._ticker(value)
            market = cls._market(value)
            if not ticker:
                continue
            if market:
                by_identity[(market, ticker)] = value
            by_ticker.setdefault(ticker, value)

        return by_identity, by_ticker

    @staticmethod
    def _find_watch(
        by_identity: dict[tuple[str, str], Any],
        by_ticker: dict[str, Any],
        *,
        ticker: str,
        market: str,
    ) -> Any | None:
        if market:
            selected = by_identity.get((market, ticker))
            if selected is not None:
                return selected
        return by_ticker.get(ticker)

    @classmethod
    def _recommendation(
        cls,
        source: Any,
        insight: Any,
    ) -> str:
        explicit = cls._text(
            cls._first(
                source,
                insight,
                names=(
                    "recommendation",
                    "decision",
                    "signal",
                    "level",
                ),
                default="",
            )
        ).upper()

        aliases = {
            "KUP": "BUY",
            "BUY": "BUY",
            "STRONG_BUY": "BUY",
            "DOKUP": "BUY",
            "TRZYMAJ": "HOLD",
            "HOLD": "HOLD",
            "WAIT": "HOLD",
            "CZEKAJ": "HOLD",
            "WATCH": "HOLD",
            "SPRZEDAJ": "SELL",
            "SELL": "SELL",
            "REDUCE": "SELL",
            "REDUKUJ": "SELL",
            "NIE ZWIĘKSZAJ": "HOLD",
        }
        if explicit in aliases:
            return aliases[explicit]

        buy_strength = cls._number(
            cls._first(
                source,
                insight,
                names=("buy_strength",),
                default=0,
            )
        )
        sell_strength = cls._number(
            cls._first(
                source,
                insight,
                names=("sell_strength",),
                default=0,
            )
        )
        score = cls._number(
            cls._first(
                source,
                insight,
                names=("score",),
                default=50,
            )
        )

        if (
            buy_strength >= max(70, sell_strength + 15)
            or score >= 75
        ):
            return "BUY"
        if (
            sell_strength >= max(70, buy_strength + 15)
            or score < 35
        ):
            return "SELL"
        return "HOLD"

    @staticmethod
    def _risk(value: Any) -> str:
        risk = str(value or "").strip().upper()
        aliases = {
            "LOW": "LOW",
            "NISKIE": "LOW",
            "MEDIUM": "MEDIUM",
            "MODERATE": "MEDIUM",
            "ŚREDNIE": "MEDIUM",
            "HIGH": "HIGH",
            "WYSOKIE": "HIGH",
        }
        return aliases.get(risk, "UNKNOWN")

    @classmethod
    def _first(
        cls,
        *values: Any,
        names: tuple[str, ...],
        default: Any = None,
    ) -> Any:
        for value in values:
            if value is None:
                continue
            found = cls._read(
                value,
                *names,
                default=None,
            )
            if found is not None and found != "":
                return found
        return default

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

    @classmethod
    def _strings(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            text = value.strip()
            return [text] if text else []
        return [
            text
            for item in cls._items(value)
            if (text := cls._text(item))
        ]

    @staticmethod
    def _unique_strings(
        values: Iterable[Any],
    ) -> tuple[str, ...]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            text = str(value or "").strip()
            if not text or text in seen:
                continue
            seen.add(text)
            result.append(text)
        return tuple(result)

    @staticmethod
    def _text(value: Any) -> str:
        return str(value or "").strip()

    @classmethod
    def _ticker(cls, value: Any) -> str:
        return cls._text(
            cls._read(value, "ticker", default="")
        ).upper()

    @classmethod
    def _market(cls, value: Any) -> str:
        return cls._text(
            cls._read(value, "market", default="")
        ).upper()

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def _positive(cls, value: Any) -> float:
        number = cls._number(value)
        return number if number > 0 else 0.0

    @classmethod
    def _optional_positive(
        cls,
        value: Any,
    ) -> float | None:
        number = cls._optional_number(value)
        if number is None or number <= 0:
            return None
        return number

    @staticmethod
    def _optional_number(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _optional_integer(value: Any) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(round(float(value)))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _integer(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0

    @classmethod
    def _score(cls, value: Any) -> int:
        return max(0, min(100, cls._integer(value)))
