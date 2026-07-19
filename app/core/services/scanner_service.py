"""
Scanner Service
Inwestor 4.0 RC1

Centralny punkt dostępu do danych technicznych zapisanych
w tabeli scanner_results.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.database.db import connect


@dataclass(slots=True)
class ScannerSnapshot:
    """Ujednolicony wynik ostatniego skanu technicznego spółki."""

    ticker: str
    name: str
    market: str
    currency: str
    provider_ticker: str
    scan_time: str

    price: float

    ema20: float
    ema50: float
    ema200: float

    rsi: float
    macd: float
    macd_signal: float
    atr: float
    volume_ratio: float

    support: float
    resistance: float
    distance_support_pct: float
    upside_resistance_pct: float

    trend: str
    technical_score: int
    scan_signal: str

    @property
    def normalized_trend(self) -> str:
        """
        Zwraca trend w formacie używanym przez PortfolioIntelligence.

        WZROSTOWY -> UP
        SPADKOWY  -> DOWN
        pozostałe -> NEUTRAL
        """

        value = self.trend.strip().upper()

        if value in {"WZROSTOWY", "UP", "BULLISH"}:
            return "UP"

        if value in {"SPADKOWY", "DOWN", "BEARISH"}:
            return "DOWN"

        return "NEUTRAL"


class ScannerService:
    """Udostępnia aktualne wyniki skanera technicznego."""

    @staticmethod
    def _from_row(row) -> ScannerSnapshot:
        return ScannerSnapshot(
            ticker=str(row["ticker"]),
            name=str(row["name"]),
            market=str(row["market"]),
            currency=str(row["currency"]),
            provider_ticker=str(row["provider_ticker"]),
            scan_time=str(row["scan_time"]),
            price=float(row["price"]),
            ema20=float(row["ema20"]),
            ema50=float(row["ema50"]),
            ema200=float(row["ema200"]),
            rsi=float(row["rsi"]),
            macd=float(row["macd"]),
            macd_signal=float(row["macd_signal"]),
            atr=float(row["atr"]),
            volume_ratio=float(row["volume_ratio"]),
            support=float(row["support"]),
            resistance=float(row["resistance"]),
            distance_support_pct=float(
                row["distance_support_pct"]
            ),
            upside_resistance_pct=float(
                row["upside_resistance_pct"]
            ),
            trend=str(row["trend"]),
            technical_score=int(row["score"]),
            scan_signal=str(row["scan_signal"]),
        )

    def get_scan(self, ticker: str) -> ScannerSnapshot | None:
        """Zwraca wynik skanera dla jednego tickera."""

        normalized_ticker = str(ticker).strip().upper()

        if not normalized_ticker:
            return None

        connection = connect()

        try:
            row = connection.execute(
                """
                SELECT *
                FROM scanner_results
                WHERE UPPER(ticker) = ?
                """,
                (normalized_ticker,),
            ).fetchone()

            if row is None:
                return None

            return self._from_row(row)
        finally:
            connection.close()

    def get_scans(
        self,
        tickers: Iterable[str],
    ) -> dict[str, ScannerSnapshot]:
        """
        Zwraca wyniki dla wskazanych tickerów.

        Wyniki są zwracane jako słownik:
        ticker -> ScannerSnapshot
        """

        normalized = sorted(
            {
                str(ticker).strip().upper()
                for ticker in tickers
                if str(ticker).strip()
            }
        )

        if not normalized:
            return {}

        placeholders = ",".join("?" for _ in normalized)
        connection = connect()

        try:
            rows = connection.execute(
                f"""
                SELECT *
                FROM scanner_results
                WHERE UPPER(ticker) IN ({placeholders})
                """,
                normalized,
            ).fetchall()

            return {
                str(row["ticker"]).upper(): self._from_row(row)
                for row in rows
            }
        finally:
            connection.close()

    def get_latest_scans(
        self,
        limit: int | None = None,
    ) -> list[ScannerSnapshot]:
        """
        Zwraca dostępne wyniki skanera, uporządkowane
        od najwyższej oceny technicznej.
        """

        sql = """
            SELECT *
            FROM scanner_results
            ORDER BY score DESC, ticker ASC
        """
        parameters: tuple[int, ...] = ()

        if limit is not None:
            safe_limit = max(1, int(limit))
            sql += " LIMIT ?"
            parameters = (safe_limit,)

        connection = connect()

        try:
            rows = connection.execute(sql, parameters).fetchall()
            return [self._from_row(row) for row in rows]
        finally:
            connection.close()


scanner_service = ScannerService()
