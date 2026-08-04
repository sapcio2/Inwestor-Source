"""
Transaction Sizing Engine
=========================

RC1.3.0e.1b:
- deterministyczne wyznaczanie wielkości nowej transakcji,
- uwzględnienie gotówki, koncentracji, jakości decyzji i Market Regime,
- brak zależności od GUI, FastAPI i bazy danych.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from math import floor
from typing import Any, Iterable


@dataclass(frozen=True, slots=True)
class TransactionSizing:
    ticker: str
    status: str
    suggested_quantity: int
    suggested_amount: float
    standard_amount: float
    regime_adjusted_amount: float
    max_position_amount: float
    available_cash: float
    cash_after_purchase: float
    cash_pct_after_purchase: float
    position_weight_after_pct: float
    position_size_pct: int
    blocking_reason: str
    summary: str
    max_affordable_amount: float = 0.0
    missing_cash_for_standard_amount: float = 0.0
    standard_amount_usage_pct: float = 0.0
    required_cash_buffer_amount: float = 0.0
    missing_cash_to_start_purchase: float = 0.0


class TransactionSizingEngine:
    """Wylicza bezpieczną wielkość transakcji dla jednej okazji."""

    VALID_STATUSES = {
        "READY",
        "REDUCED",
        "WATCH",
        "BLOCKED",
        "INSUFFICIENT_DATA",
    }

    DEFAULT_STANDARD_PORTFOLIO_PCT = 5.0
    DEFAULT_MAX_POSITION_PCT = 15.0
    DEFAULT_MIN_CASH_PCT = 10.0

    def build(
        self,
        *,
        ticker: str = "",
        current_price: float | None = None,
        score: int | None = None,
        confidence: int | None = None,
        risk: str = "UNKNOWN",
        portfolio_value: float | None = None,
        available_cash: float | None = None,
        positions: Iterable[Any] = (),
        market_regime: Any | None = None,
        blocking_reason: str = "",
        max_position_pct: float = DEFAULT_MAX_POSITION_PCT,
    ) -> TransactionSizing:
        ticker_name = str(ticker or "").strip().upper()
        price = self._number(current_price)
        portfolio = max(0.0, self._number(portfolio_value))
        cash = max(0.0, self._number(available_cash))
        blocker = str(blocking_reason or "").strip()

        if not ticker_name or price <= 0.0 or portfolio <= 0.0:
            return self._empty(
                ticker=ticker_name,
                status="INSUFFICIENT_DATA",
                available_cash=cash,
                portfolio_value=portfolio,
                blocking_reason=(
                    blocker
                    or "Brak ceny, tickera albo wartości portfela."
                ),
            )

        if blocker:
            return self._empty(
                ticker=ticker_name,
                status="BLOCKED",
                available_cash=cash,
                portfolio_value=portfolio,
                blocking_reason=blocker,
            )

        regime_pct = self._integer(
            self._read(
                market_regime,
                "position_size_pct",
                default=50,
            )
        )
        regime_pct = max(0, min(100, regime_pct))
        min_cash_pct = self._number(
            self._read(
                market_regime,
                "cash_target_min_pct",
                default=self.DEFAULT_MIN_CASH_PCT,
            )
        )
        min_cash_pct = max(0.0, min(100.0, min_cash_pct))

        quality_factor = self._quality_factor(
            score=score,
            confidence=confidence,
            risk=risk,
        )
        standard_amount = (
            portfolio * self.DEFAULT_STANDARD_PORTFOLIO_PCT / 100.0
        )
        regime_adjusted = (
            standard_amount
            * regime_pct / 100.0
            * quality_factor
        )

        current_position = sum(
            self._position_value(row)
            for row in positions
            if self._ticker(row) == ticker_name
        )
        max_position_value = portfolio * max_position_pct / 100.0
        concentration_capacity = max(
            0.0,
            max_position_value - current_position,
        )
        required_cash = portfolio * min_cash_pct / 100.0
        required_cash_display = self._money(required_cash)
        cash_capacity = max(0.0, cash - required_cash)
        missing_cash_to_start = self._money(
            max(
                0.0,
                required_cash_display + price - cash,
            )
        )

        max_affordable_amount = max(
            0.0,
            min(
                concentration_capacity,
                cash_capacity,
                cash,
            ),
        )
        allowed_amount = min(
            regime_adjusted,
            max_affordable_amount,
        )
        quantity = floor(allowed_amount / price)
        suggested_amount = quantity * price

        if quantity <= 0:
            reason = self._blocking_reason(
                cash=cash,
                price=price,
                cash_capacity=cash_capacity,
                concentration_capacity=concentration_capacity,
            )
            return self._empty(
                ticker=ticker_name,
                status="WATCH",
                available_cash=cash,
                portfolio_value=portfolio,
                standard_amount=standard_amount,
                regime_adjusted_amount=regime_adjusted,
                max_position_amount=concentration_capacity,
                position_size_pct=regime_pct,
                max_affordable_amount=max_affordable_amount,
                required_cash_buffer_amount=required_cash_display,
                missing_cash_to_start_purchase=missing_cash_to_start,
                blocking_reason=reason,
            )

        cash_after = max(0.0, cash - suggested_amount)
        new_portfolio_value = portfolio + suggested_amount
        position_after = current_position + suggested_amount
        cash_pct_after = (
            cash_after / new_portfolio_value * 100.0
            if new_portfolio_value > 0
            else 0.0
        )
        position_weight_after = (
            position_after / new_portfolio_value * 100.0
            if new_portfolio_value > 0
            else 0.0
        )

        reduced = (
            suggested_amount + 0.01 < standard_amount
            or regime_pct < 100
            or quality_factor < 0.999
        )
        status = "REDUCED" if reduced else "READY"
        usage_pct = (
            suggested_amount / standard_amount * 100.0
            if standard_amount > 0.0
            else 0.0
        )
        missing_cash = max(
            0.0,
            standard_amount - max_affordable_amount,
        )
        summary = (
            f"{ticker_name}: {quantity} szt. za około "
            f"{suggested_amount:.2f} PLN. Po zakupie gotówka wyniesie "
            f"{cash_pct_after:.2f}%, a udział pozycji "
            f"{position_weight_after:.2f}%."
        )

        return TransactionSizing(
            ticker=ticker_name,
            status=status,
            suggested_quantity=quantity,
            suggested_amount=round(suggested_amount, 2),
            standard_amount=round(standard_amount, 2),
            regime_adjusted_amount=round(regime_adjusted, 2),
            max_position_amount=round(concentration_capacity, 2),
            available_cash=round(cash, 2),
            cash_after_purchase=round(cash_after, 2),
            cash_pct_after_purchase=round(cash_pct_after, 2),
            position_weight_after_pct=round(position_weight_after, 2),
            position_size_pct=regime_pct,
            blocking_reason="",
            summary=summary,
            max_affordable_amount=round(max_affordable_amount, 2),
            missing_cash_for_standard_amount=round(missing_cash, 2),
            standard_amount_usage_pct=round(usage_pct, 2),
            required_cash_buffer_amount=required_cash_display,
            missing_cash_to_start_purchase=missing_cash_to_start,
        )

    def _quality_factor(
        self,
        *,
        score: int | None,
        confidence: int | None,
        risk: str,
    ) -> float:
        score_value = max(0, min(100, self._integer(score)))
        confidence_value = max(
            0,
            min(100, self._integer(confidence)),
        )
        quality = (score_value + confidence_value) / 200.0
        risk_factor = {
            "LOW": 1.00,
            "MEDIUM": 0.80,
            "HIGH": 0.50,
            "UNKNOWN": 0.70,
        }.get(str(risk or "UNKNOWN").strip().upper(), 0.70)
        return max(0.25, min(1.0, quality * risk_factor))

    def _empty(
        self,
        *,
        ticker: str,
        status: str,
        available_cash: float,
        blocking_reason: str,
        portfolio_value: float = 0.0,
        standard_amount: float = 0.0,
        regime_adjusted_amount: float = 0.0,
        max_position_amount: float = 0.0,
        position_size_pct: int = 0,
        max_affordable_amount: float = 0.0,
        required_cash_buffer_amount: float = 0.0,
        missing_cash_to_start_purchase: float = 0.0,
    ) -> TransactionSizing:
        cash_pct = (
            available_cash / portfolio_value * 100.0
            if portfolio_value > 0.0
            else 0.0
        )
        missing_cash = max(
            0.0,
            standard_amount - max_affordable_amount,
        )
        summary = self._watch_summary(
            status=status,
            blocking_reason=blocking_reason,
            available_cash=available_cash,
            cash_pct=cash_pct,
            max_affordable_amount=max_affordable_amount,
            required_cash_buffer_amount=required_cash_buffer_amount,
            missing_cash_to_start_purchase=(
                missing_cash_to_start_purchase
            ),
        )
        return TransactionSizing(
            ticker=ticker,
            status=status,
            suggested_quantity=0,
            suggested_amount=0.0,
            standard_amount=round(standard_amount, 2),
            regime_adjusted_amount=round(regime_adjusted_amount, 2),
            max_position_amount=round(max_position_amount, 2),
            available_cash=round(available_cash, 2),
            cash_after_purchase=round(available_cash, 2),
            cash_pct_after_purchase=round(cash_pct, 2),
            position_weight_after_pct=0.0,
            position_size_pct=position_size_pct,
            blocking_reason=blocking_reason,
            summary=summary,
            max_affordable_amount=round(max_affordable_amount, 2),
            missing_cash_for_standard_amount=round(missing_cash, 2),
            standard_amount_usage_pct=0.0,
            required_cash_buffer_amount=self._money(
                required_cash_buffer_amount
            ),
            missing_cash_to_start_purchase=self._money(
                missing_cash_to_start_purchase
            ),
        )

    @staticmethod
    def _watch_summary(
        *,
        status: str,
        blocking_reason: str,
        available_cash: float,
        cash_pct: float,
        max_affordable_amount: float,
        required_cash_buffer_amount: float,
        missing_cash_to_start_purchase: float,
    ) -> str:
        prefix = (
            "Zakup został zablokowany."
            if status == "BLOCKED"
            else "Zakup pozostaje na obserwacji."
        )
        parts = [
            prefix,
            blocking_reason,
            (
                f"Dostępna gotówka: {available_cash:.2f} PLN "
                f"({cash_pct:.2f}% portfela)."
            ),
        ]
        if required_cash_buffer_amount > 0.0:
            parts.append(
                f"Wymagany bufor gotówki: "
                f"{required_cash_buffer_amount:.2f} PLN."
            )
        if max_affordable_amount > 0.0:
            parts.append(
                f"Maksymalna bezpieczna kwota zakupu: "
                f"{max_affordable_amount:.2f} PLN."
            )
        else:
            parts.append(
                "Obecnie nie ma wolnej kwoty ponad wymagany bufor."
            )
        if missing_cash_to_start_purchase > 0.0:
            parts.append(
                f"Do rozpoczęcia zakupu z zachowaniem bufora "
                f"brakuje {missing_cash_to_start_purchase:.2f} PLN."
            )
        return " ".join(part for part in parts if part)

    @staticmethod
    def _blocking_reason(
        *,
        cash: float,
        price: float,
        cash_capacity: float,
        concentration_capacity: float,
    ) -> str:
        if cash < price:
            return "Wolna gotówka nie wystarcza na jedną akcję."
        if cash_capacity < price:
            return "Wymagany bufor gotówki blokuje zakup."
        if concentration_capacity < price:
            return "Limit maksymalnego udziału pozycji blokuje zakup."
        return "Wyliczona bezpieczna transza jest mniejsza niż jedna akcja."

    @staticmethod
    def _read(value: Any, name: str, default: Any = None) -> Any:
        if isinstance(value, dict):
            return value.get(name, default)
        if value is not None and hasattr(value, name):
            return getattr(value, name)
        return default

    @classmethod
    def _ticker(cls, value: Any) -> str:
        return str(
            cls._read(value, "ticker", default="") or ""
        ).strip().upper()

    @classmethod
    def _position_value(cls, value: Any) -> float:
        return max(
            0.0,
            cls._number(
                cls._read(
                    value,
                    "value_pln",
                    default=0.0,
                )
            ),
        )

    @staticmethod
    def _money(value: Any) -> float:
        try:
            decimal_value = Decimal(str(value or 0))
        except Exception:
            decimal_value = Decimal("0")
        return float(
            decimal_value.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
        )

    @staticmethod
    def _number(value: Any) -> float:
        try:
            return float(value or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _integer(value: Any) -> int:
        try:
            return int(round(float(value or 0)))
        except (TypeError, ValueError):
            return 0


transaction_sizing_engine = TransactionSizingEngine()
