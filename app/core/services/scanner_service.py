"""
Scanner Service
Inwestor 4.0 RC1

Centralny punkt dostępu do danych technicznych zapisanych
w tabeli scanner_results.

RC1.30.3b.2a:
- jednoznaczna identyfikacja przez rynek + ticker,
- zgodność wsteczna dla wywołań po samym tickerze,
- bezpieczne zachowanie przy kolizji tickerów między rynkami.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.core.instrument_identity import (
    instrument_key,
    normalize_market,
    normalize_ticker,
)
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
    def identity(self) -> str:
        """Zwraca stabilny klucz, np. ``GPW:BDX``."""

        return instrument_key(
            self.ticker,
            self.market,
        )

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

    def get_scan(
        self,
        ticker: str,
        market: str | None = None,
    ) -> ScannerSnapshot | None:
        """
        Zwraca wynik skanera dla instrumentu.

        Gdy podano rynek, wyszukiwanie jest jednoznaczne po parze
        ``market + ticker``.

        Dla zgodności wstecznej rynek może być pominięty. Wtedy wynik
        jest zwracany tylko wtedy, gdy ticker występuje w bazie dokładnie
        raz. Przy kolizji między rynkami zwracane jest ``None``, aby nie
        wybrać przypadkowo niewłaściwego instrumentu.
        """

        normalized_ticker = normalize_ticker(ticker)
        normalized_market = normalize_market(market)

        if not normalized_ticker:
            return None

        connection = connect()

        try:
            if normalized_market:
                row = connection.execute(
                    """
                    SELECT *
                    FROM scanner_results
                    WHERE UPPER(market) = ?
                      AND UPPER(ticker) = ?
                    """,
                    (
                        normalized_market,
                        normalized_ticker,
                    ),
                ).fetchone()

                return self._from_row(row) if row else None

            rows = connection.execute(
                """
                SELECT *
                FROM scanner_results
                WHERE UPPER(ticker) = ?
                ORDER BY UPPER(market)
                LIMIT 2
                """,
                (normalized_ticker,),
            ).fetchall()

            if len(rows) != 1:
                return None

            return self._from_row(rows[0])
        finally:
            connection.close()

    def get_scan_by_identity(
        self,
        market: str,
        ticker: str,
    ) -> ScannerSnapshot | None:
        """Jednoznaczny skrót do odczytu po ``market + ticker``."""

        return self.get_scan(
            ticker=ticker,
            market=market,
        )

    def get_scans(
        self,
        tickers: Iterable[str],
        market: str | None = None,
    ) -> dict[str, ScannerSnapshot]:
        """
        Zwraca wyniki dla wskazanych tickerów.

        Gdy podano ``market``, kluczami słownika pozostają tickery,
        ponieważ wszystkie wyniki należą do jednego rynku.

        Gdy rynek nie został podany, kluczami są pełne tożsamości
        ``RYNEK:TICKER``. Zapobiega to nadpisaniu wyniku przy kolizji
        tickerów między rynkami.
        """

        normalized_tickers = sorted(
            {
                normalize_ticker(ticker)
                for ticker in tickers
                if normalize_ticker(ticker)
            }
        )
        normalized_market = normalize_market(market)

        if not normalized_tickers:
            return {}

        placeholders = ",".join("?" for _ in normalized_tickers)
        parameters: list[str] = []

        if normalized_market:
            sql = f"""
                SELECT *
                FROM scanner_results
                WHERE UPPER(market) = ?
                  AND UPPER(ticker) IN ({placeholders})
            """
            parameters.append(normalized_market)
        else:
            sql = f"""
                SELECT *
                FROM scanner_results
                WHERE UPPER(ticker) IN ({placeholders})
            """

        parameters.extend(normalized_tickers)
        sql += " ORDER BY UPPER(market), UPPER(ticker)"

        connection = connect()

        try:
            rows = connection.execute(
                sql,
                parameters,
            ).fetchall()

            if normalized_market:
                return {
                    normalize_ticker(row["ticker"]): self._from_row(row)
                    for row in rows
                }

            return {
                instrument_key(
                    row["ticker"],
                    row["market"],
                ): self._from_row(row)
                for row in rows
            }
        finally:
            connection.close()

    def get_scans_by_identity(
        self,
        identities: Iterable[tuple[str, str]],
    ) -> dict[str, ScannerSnapshot]:
        """
        Zwraca wyniki dla par ``(market, ticker)``.

        Kluczem wyniku jest zawsze ``RYNEK:TICKER``.
        """

        requested = {
            (
                normalize_market(market),
                normalize_ticker(ticker),
            )
            for market, ticker in identities
            if normalize_market(market)
            and normalize_ticker(ticker)
        }

        if not requested:
            return {}

        connection = connect()

        try:
            result: dict[str, ScannerSnapshot] = {}

            for market, ticker in sorted(requested):
                row = connection.execute(
                    """
                    SELECT *
                    FROM scanner_results
                    WHERE UPPER(market) = ?
                      AND UPPER(ticker) = ?
                    """,
                    (market, ticker),
                ).fetchone()

                if row is None:
                    continue

                snapshot = self._from_row(row)
                result[snapshot.identity] = snapshot

            return result
        finally:
            connection.close()

    def get_latest_scans(
        self,
        limit: int | None = None,
        market: str | None = None,
    ) -> list[ScannerSnapshot]:
        """
        Zwraca dostępne wyniki skanera, uporządkowane
        od najwyższej oceny technicznej.
        """

        normalized_market = normalize_market(market)
        parameters: list[object] = []

        sql = """
            SELECT *
            FROM scanner_results
        """

        if normalized_market:
            sql += " WHERE UPPER(market) = ?"
            parameters.append(normalized_market)

        sql += """
            ORDER BY score DESC, UPPER(market), UPPER(ticker)
        """

        if limit is not None:
            safe_limit = max(1, int(limit))
            sql += " LIMIT ?"
            parameters.append(safe_limit)

        connection = connect()

        try:
            rows = connection.execute(
                sql,
                parameters,
            ).fetchall()
            return [self._from_row(row) for row in rows]
        finally:
            connection.close()


scanner_service = ScannerService()
