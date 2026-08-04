"""
Market Breadth Engine
=====================

RC1.3.0d.1:
- deterministyczna ocena szerokości rynku,
- klasyfikacja BROAD_STRENGTH, NARROW_STRENGTH, MIXED,
  BROAD_WEAKNESS i UNKNOWN,
- brak zależności od internetu, GUI, FastAPI i bazy danych.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class MarketBreadth:
    state: str
    confidence: int
    advances: int | None = None
    declines: int | None = None
    unchanged: int | None = None
    advancing_pct: float | None = None
    above_ma_pct: float | None = None
    summary: str = ""
    source: str = "FOUNDATION"


class MarketBreadthEngine:
    VALID_STATES = {
        "BROAD_STRENGTH",
        "NARROW_STRENGTH",
        "MIXED",
        "BROAD_WEAKNESS",
        "UNKNOWN",
    }

    def build(
        self,
        *,
        advances: int | None = None,
        declines: int | None = None,
        unchanged: int | None = None,
        above_ma_pct: float | None = None,
        source: str = "FOUNDATION",
    ) -> MarketBreadth:
        adv = self._optional_int(advances)
        dec = self._optional_int(declines)
        flat = self._optional_int(unchanged)
        above_ma = self._optional_float(above_ma_pct)
        source_name = str(source or "FOUNDATION").strip().upper()

        if adv is None and dec is None and flat is None and above_ma is None:
            return MarketBreadth(
                state="UNKNOWN",
                confidence=40,
                summary=(
                    "Brak wystarczających danych do oceny "
                    "szerokości rynku."
                ),
                source=source_name,
            )

        adv = max(0, adv or 0)
        dec = max(0, dec or 0)
        flat = max(0, flat or 0)
        total = adv + dec + flat

        advancing_pct = (
            adv / total * 100.0
            if total > 0
            else None
        )

        state = self._state(
            advancing_pct=advancing_pct,
            above_ma_pct=above_ma,
        )
        confidence = self._confidence(
            advancing_pct=advancing_pct,
            above_ma_pct=above_ma,
        )

        return MarketBreadth(
            state=state,
            confidence=confidence,
            advances=adv if total > 0 else None,
            declines=dec if total > 0 else None,
            unchanged=flat if total > 0 else None,
            advancing_pct=(
                round(advancing_pct, 2)
                if advancing_pct is not None
                else None
            ),
            above_ma_pct=(
                round(above_ma, 2)
                if above_ma is not None
                else None
            ),
            summary=self._summary(
                state=state,
                advancing_pct=advancing_pct,
                above_ma_pct=above_ma,
            ),
            source=source_name,
        )

    @staticmethod
    def _state(
        *,
        advancing_pct: float | None,
        above_ma_pct: float | None,
    ) -> str:
        if advancing_pct is None and above_ma_pct is None:
            return "UNKNOWN"

        if (
            advancing_pct is not None
            and advancing_pct >= 65.0
            and (
                above_ma_pct is None
                or above_ma_pct >= 60.0
            )
        ):
            return "BROAD_STRENGTH"

        if (
            advancing_pct is not None
            and advancing_pct >= 55.0
            and above_ma_pct is not None
            and above_ma_pct < 50.0
        ):
            return "NARROW_STRENGTH"

        if (
            advancing_pct is not None
            and advancing_pct <= 35.0
            and (
                above_ma_pct is None
                or above_ma_pct <= 40.0
            )
        ):
            return "BROAD_WEAKNESS"

        return "MIXED"

    @staticmethod
    def _confidence(
        *,
        advancing_pct: float | None,
        above_ma_pct: float | None,
    ) -> int:
        available = sum(
            value is not None
            for value in (
                advancing_pct,
                above_ma_pct,
            )
        )
        return {
            0: 40,
            1: 70,
            2: 90,
        }[available]

    @staticmethod
    def _summary(
        *,
        state: str,
        advancing_pct: float | None,
        above_ma_pct: float | None,
    ) -> str:
        advance_text = (
            f"{advancing_pct:.1f}% spółek rośnie"
            if advancing_pct is not None
            else "brak pełnych danych o wzrostach"
        )
        ma_text = (
            f"{above_ma_pct:.1f}% jest powyżej średniej"
            if above_ma_pct is not None
            else "brak danych o średniej"
        )

        return {
            "BROAD_STRENGTH": (
                f"Szeroki rynek potwierdza siłę trendu: "
                f"{advance_text}, {ma_text}."
            ),
            "NARROW_STRENGTH": (
                f"Wzrost rynku jest wąski: {advance_text}, "
                f"ale {ma_text}."
            ),
            "BROAD_WEAKNESS": (
                f"Słabość obejmuje szeroki rynek: "
                f"{advance_text}, {ma_text}."
            ),
            "MIXED": (
                f"Szerokość rynku jest mieszana: "
                f"{advance_text}, {ma_text}."
            ),
            "UNKNOWN": (
                "Brak wystarczających danych do oceny "
                "szerokości rynku."
            ),
        }[state]

    @staticmethod
    def _optional_int(value: Any) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _optional_float(value: Any) -> float | None:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


market_breadth_engine = MarketBreadthEngine()
