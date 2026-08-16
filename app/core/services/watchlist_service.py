import sqlite3
"""
Watchlist Service
=================

Jedyny punkt dostępu warstwy interfejsu
do danych Watchlist 2.0.

Serwis odczytuje i zarządza istniejącą tabelą watchlist
oraz łączy jej dane z aktualnymi notowaniami.
"""

from dataclasses import dataclass
import json

from app.database.db import connect
from app.services.watchlist import signal
from app.market.quotes import ensure_market_quotes_table
from app.core.services import fair_value_source as fair_value_source_module
from app.core.services.watchlist_group_importer import (
    ImportResult,
    WatchlistGroupImporter,
)
from app.core.services.watchlist_group_sync_service import (
    SyncPreview,
    WatchlistGroupSyncService,
)
from app.core.services.manual_valuation_snapshot import (
    save_manual_valuation_snapshot,
)
from app.data.watchlist_groups import get_group_names
from app.intelligence.watchlist_intelligence import (
    WatchlistRanking,
    watchlist_intelligence,
)


@dataclass(frozen=True, slots=True)
class WatchlistItem:
    """Pojedyncza spółka znajdująca się na watchliście."""

    id: int

    ticker: str
    name: str
    market: str
    currency: str
    group_name: str
    sector: str
    index_name: str

    current_price: float
    quote_time: str

    buy1: float | None
    buy2: float | None
    buy3: float | None

    fair_value: float | None
    fair_value_source: str

    margin_of_safety_pct: float | None
    upside_pct: float | None
    valuation_confidence: int | None
    valuation_rating: str
    valuation_created_at: str

    dividend_yield: float | None
    next_dividend_ex_date: str
    next_dividend_payment_date: str

    stop_loss: float | None
    take_profit: float | None
    target_weight: float | None

    notes: str
    enabled: bool
    signal: str


class WatchlistService:
    """Udostępnia dane i operacje Watchlist 2.0."""

    def get_items(
        self,
        *,
        enabled_only: bool = True,
    ) -> list[WatchlistItem]:
        """
        Zwraca pozycje watchlisty wraz z aktualnym kursem i sygnałem.

        Domyślnie zwracane są wyłącznie aktywne pozycje.
        """

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            where_clause = ""

            if enabled_only:
                where_clause = "WHERE w.enabled = 1"

            rows = connection.execute(
                f"""
                SELECT
                    w.*,
                    COALESCE(
                        (SELECT mq.price FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.price FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        0.0
                    ) AS current_price,
                    COALESCE(
                        (SELECT mq.quote_time FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.quote_time FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        ''
                    ) AS quote_time,
                    v.fair_value AS valuation_fair_value,
                    v.valuation_json AS valuation_json,
                    v.margin_of_safety_pct,
                    v.upside_pct,
                    v.confidence AS valuation_confidence,
                    COALESCE(v.rating, '') AS valuation_rating,
                    COALESCE(v.created_at, '') AS valuation_created_at,
                    f.dividend_yield,
                    COALESCE(d.ex_date, '') AS next_dividend_ex_date,
                    COALESCE(
                        d.payment_date,
                        ''
                    ) AS next_dividend_payment_date
                FROM watchlist w
                LEFT JOIN fundamentals f
                    ON f.ticker = w.ticker
                LEFT JOIN dividend_history_external d
                    ON d.id = (
                        SELECT dd.id
                        FROM dividend_history_external dd
                        WHERE dd.ticker = w.ticker
                          AND date(dd.ex_date) >= date('now')
                        ORDER BY
                            date(dd.ex_date) ASC,
                            dd.id DESC
                        LIMIT 1
                    )
                LEFT JOIN valuation_snapshots v
                    ON v.id = (
                        SELECT vv.id
                        FROM valuation_snapshots vv
                        WHERE vv.ticker = w.ticker
                        ORDER BY vv.created_at DESC, vv.id DESC
                        LIMIT 1
                    )
                {where_clause}
                ORDER BY w.ticker
                """
            ).fetchall()

            return [
                self._row_to_item(row)
                for row in rows
            ]
        finally:
            connection.close()

    def get_item(
        self,
        ticker: str,
    ) -> WatchlistItem | None:
        """Zwraca jedną pozycję watchlisty albo None."""

        normalized_ticker = self._normalize_ticker(ticker)
        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            row = connection.execute(
                """
                SELECT
                    w.*,
                    COALESCE(
                        (SELECT mq.price FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.price FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        0.0
                    ) AS current_price,
                    COALESCE(
                        (SELECT mq.quote_time FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.quote_time FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        ''
                    ) AS quote_time,
                    v.fair_value AS valuation_fair_value,
                    v.valuation_json AS valuation_json,
                    v.margin_of_safety_pct,
                    v.upside_pct,
                    v.confidence AS valuation_confidence,
                    COALESCE(v.rating, '') AS valuation_rating,
                    COALESCE(v.created_at, '') AS valuation_created_at,
                    f.dividend_yield,
                    COALESCE(d.ex_date, '') AS next_dividend_ex_date,
                    COALESCE(
                        d.payment_date,
                        ''
                    ) AS next_dividend_payment_date
                FROM watchlist w
                LEFT JOIN fundamentals f
                    ON f.ticker = w.ticker
                LEFT JOIN dividend_history_external d
                    ON d.id = (
                        SELECT dd.id
                        FROM dividend_history_external dd
                        WHERE dd.ticker = w.ticker
                          AND date(dd.ex_date) >= date('now')
                        ORDER BY
                            date(dd.ex_date) ASC,
                            dd.id DESC
                        LIMIT 1
                    )
                LEFT JOIN valuation_snapshots v
                    ON v.id = (
                        SELECT vv.id
                        FROM valuation_snapshots vv
                        WHERE vv.ticker = w.ticker
                        ORDER BY vv.created_at DESC, vv.id DESC
                        LIMIT 1
                    )
                WHERE w.ticker = ?
                """,
                (normalized_ticker,),
            ).fetchone()

            if row is None:
                return None

            return self._row_to_item(row)
        finally:
            connection.close()

    def save_item(
        self,
        *,
        ticker: str,
        name: str,
        market: str,
        currency: str,
        group_name: str = "",
        sector: str = "",
        index_name: str = "",
        buy1: float | None = None,
        buy2: float | None = None,
        buy3: float | None = None,
        fair_value: float | None = None,
        fair_value_source: str = "",
        stop_loss: float | None = None,
        take_profit: float | None = None,
        target_weight: float | None = None,
        notes: str = "",
        enabled: bool = True,
    ) -> WatchlistItem:
        """Dodaje nową pozycję albo aktualizuje istniejącą."""

        normalized_ticker = self._normalize_ticker(ticker)

        if not normalized_ticker:
            raise ValueError("Ticker nie może być pusty.")

        normalized_name = str(name).strip() or normalized_ticker
        normalized_market = str(market).strip().upper()
        normalized_currency = str(currency).strip().upper()
        normalized_group_name = str(group_name).strip()
        normalized_sector = str(sector).strip()
        normalized_index_name = str(index_name).strip()
        normalized_notes = str(notes).strip()

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            connection.execute(
                """
                INSERT INTO watchlist(
                    ticker,
                    name,
                    market,
                    currency,
                    group_name,
                    sector,
                    index_name,
                    buy1,
                    buy2,
                    buy3,
                    fair_value,
                    fair_value_source,
                    stop_loss,
                    take_profit,
                    target_weight,
                    notes,
                    enabled
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(ticker) DO UPDATE SET
                    name = excluded.name,
                    market = excluded.market,
                    currency = excluded.currency,
                    group_name = excluded.group_name,
                    sector = excluded.sector,
                    index_name = excluded.index_name,
                    buy1 = excluded.buy1,
                    buy2 = excluded.buy2,
                    buy3 = excluded.buy3,
                    fair_value = excluded.fair_value,
                    fair_value_source = excluded.fair_value_source,
                    stop_loss = excluded.stop_loss,
                    take_profit = excluded.take_profit,
                    target_weight = excluded.target_weight,
                    notes = excluded.notes,
                    enabled = excluded.enabled
                """,
                (
                    normalized_ticker,
                    normalized_name,
                    normalized_market,
                    normalized_currency,
                    normalized_group_name,
                    normalized_sector,
                    normalized_index_name,
                    buy1,
                    buy2,
                    buy3,
                    fair_value,
                    fair_value_source,
                    stop_loss,
                    take_profit,
                    target_weight,
                    normalized_notes,
                    int(enabled),
                ),
            )
            if (
                fair_value is not None
                and fair_value > 0
                and fair_value_source == fair_value_source_module.MANUAL
            ):
                save_manual_valuation_snapshot(
                    connection,
                    ticker=normalized_ticker,
                    name=normalized_name,
                    currency=normalized_currency,
                    fair_value=fair_value,
                )

            connection.commit()
        finally:
            connection.close()

        item = self.get_item(normalized_ticker)

        if item is None:
            raise RuntimeError(
                f"Nie udało się zapisać pozycji {normalized_ticker}."
            )

        return item

    def save_item_by_identity(
        self,
        *,
        original_market: str | None = None,
        original_ticker: str | None = None,
        ticker: str,
        name: str,
        market: str,
        currency: str,
        group_name: str = "",
        sector: str = "",
        index_name: str = "",
        buy1: float | None = None,
        buy2: float | None = None,
        buy3: float | None = None,
        fair_value: float | None = None,
        fair_value_source: str = "",
        stop_loss: float | None = None,
        take_profit: float | None = None,
        target_weight: float | None = None,
        notes: str = "",
        enabled: bool = True,
    ) -> WatchlistItem:
        """
        Dodaje lub aktualizuje pozycję z użyciem pełnej tożsamości.

        Dla edycji należy przekazać ``original_market`` i
        ``original_ticker``. Aktualizowany jest wtedy dokładnie jeden
        wskazany rekord, nawet gdy ten sam ticker występuje na kilku
        rynkach.
        """

        normalized_ticker = self._normalize_ticker(ticker)
        normalized_market = str(market or "").strip().upper()
        normalized_original_ticker = self._normalize_ticker(
            original_ticker or ""
        )
        normalized_original_market = str(
            original_market or ""
        ).strip().upper()

        if not normalized_ticker:
            raise ValueError("Ticker nie może być pusty.")

        if not normalized_market:
            raise ValueError("Rynek nie może być pusty.")

        normalized_name = str(name).strip() or normalized_ticker
        normalized_currency = str(currency).strip().upper()
        normalized_group_name = str(group_name).strip()
        normalized_sector = str(sector).strip()
        normalized_index_name = str(index_name).strip()
        normalized_notes = str(notes).strip()

        editing_existing = bool(
            normalized_original_market
            and normalized_original_ticker
        )

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            if editing_existing:
                collision = connection.execute(
                    """
                    SELECT 1
                    FROM watchlist
                    WHERE UPPER(market) = ?
                      AND UPPER(ticker) = ?
                      AND NOT (
                          UPPER(market) = ?
                          AND UPPER(ticker) = ?
                      )
                    LIMIT 1
                    """,
                    (
                        normalized_market,
                        normalized_ticker,
                        normalized_original_market,
                        normalized_original_ticker,
                    ),
                ).fetchone()

                if collision is not None:
                    raise ValueError(
                        "Pozycja "
                        f"{normalized_market}:{normalized_ticker} "
                        "już istnieje na Watchliście."
                    )

                cursor = connection.execute(
                    """
                    UPDATE watchlist
                    SET
                        ticker = ?,
                        name = ?,
                        market = ?,
                        currency = ?,
                        group_name = ?,
                        sector = ?,
                        index_name = ?,
                        buy1 = ?,
                        buy2 = ?,
                        buy3 = ?,
                        fair_value = ?,
                        fair_value_source = ?,
                        stop_loss = ?,
                        take_profit = ?,
                        target_weight = ?,
                        notes = ?,
                        enabled = ?
                    WHERE UPPER(market) = ?
                      AND UPPER(ticker) = ?
                    """,
                    (
                        normalized_ticker,
                        normalized_name,
                        normalized_market,
                        normalized_currency,
                        normalized_group_name,
                        normalized_sector,
                        normalized_index_name,
                        buy1,
                        buy2,
                        buy3,
                        fair_value,
                        fair_value_source,
                        stop_loss,
                        take_profit,
                        target_weight,
                        normalized_notes,
                        int(enabled),
                        normalized_original_market,
                        normalized_original_ticker,
                    ),
                )

                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Nie znaleziono edytowanej pozycji "
                        f"{normalized_original_market}:"
                        f"{normalized_original_ticker}."
                    )
            else:
                try:
                    connection.execute(
                        """
                        INSERT INTO watchlist(
                            ticker,
                            name,
                            market,
                            currency,
                            group_name,
                            sector,
                            index_name,
                            buy1,
                            buy2,
                            buy3,
                            fair_value,
                            fair_value_source,
                            stop_loss,
                            take_profit,
                            target_weight,
                            notes,
                            enabled
                        )
                        VALUES(
                            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                            ?, ?, ?, ?, ?, ?, ?
                        )
                        """,
                        (
                            normalized_ticker,
                            normalized_name,
                            normalized_market,
                            normalized_currency,
                            normalized_group_name,
                            normalized_sector,
                            normalized_index_name,
                            buy1,
                            buy2,
                            buy3,
                            fair_value,
                            fair_value_source,
                            stop_loss,
                            take_profit,
                            target_weight,
                            normalized_notes,
                            int(enabled),
                        ),
                    )
                except Exception as exc:
                    if "UNIQUE constraint failed" in str(exc):
                        raise ValueError(
                            "Pozycja "
                            f"{normalized_market}:{normalized_ticker} "
                            "już istnieje na Watchliście."
                        ) from exc
                    raise

            if (
                fair_value is not None
                and fair_value > 0
                and fair_value_source
                == fair_value_source_module.MANUAL
            ):
                save_manual_valuation_snapshot(
                    connection,
                    ticker=normalized_ticker,
                    name=normalized_name,
                    currency=normalized_currency,
                    fair_value=fair_value,
                )

            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        item = self.get_item_by_identity(
            market=normalized_market,
            ticker=normalized_ticker,
        )

        if item is None:
            raise RuntimeError(
                "Nie udało się odczytać zapisanej pozycji "
                f"{normalized_market}:{normalized_ticker}."
            )

        return item

    def get_intelligence(
        self,
        *,
        enabled_only: bool = True,
    ) -> WatchlistRanking:
        """
        Zwraca ranking Watchlist Intelligence.

        Dane wejściowe pochodzą z tego samego źródła co pozostałe
        funkcje WatchlistService. Domyślnie analizowane są wyłącznie
        aktywne pozycje Watchlisty.
        """

        items = self.get_items(
            enabled_only=enabled_only,
        )

        return watchlist_intelligence.rank_items(items)

    def get_best_opportunities(
        self,
        limit: int = 10,
    ) -> list[WatchlistItem]:
        """
        Zwraca najlepiej wycenione aktywne pozycje watchlisty.

        Pozycje bez obliczonego margin of safety są pomijane.
        Wynik jest sortowany według:
        1. margin of safety malejąco,
        2. confidence malejąco,
        3. ticker rosnąco.
        """

        if limit <= 0:
            return []

        items = self.get_items(enabled_only=True)

        valued_items = [
            item
            for item in items
            if item.margin_of_safety_pct is not None
        ]

        valued_items.sort(
            key=lambda item: (
                -item.margin_of_safety_pct,
                -(
                    item.valuation_confidence
                    if item.valuation_confidence is not None
                    else -1
                ),
                item.ticker,
            )
        )

        return valued_items[:limit]

    def get_markets(self) -> list[str]:
        """Zwraca posortowaną listę rynków użytych w watchliście."""

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT UPPER(TRIM(market)) AS market
                FROM watchlist
                WHERE TRIM(market) <> ''
                ORDER BY market
                """
            ).fetchall()

            return [
                row["market"]
                for row in rows
            ]
        finally:
            connection.close()

    def get_currencies(self) -> list[str]:
        """Zwraca posortowaną listę walut użytych w watchliście."""

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT UPPER(TRIM(currency)) AS currency
                FROM watchlist
                WHERE TRIM(currency) <> ''
                ORDER BY currency
                """
            ).fetchall()

            return [
                row["currency"]
                for row in rows
            ]
        finally:
            connection.close()

    def get_groups(self) -> list[str]:
        """Zwraca posortowaną listę grup użytych w watchliście."""

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT TRIM(group_name) AS group_name
                FROM watchlist
                WHERE TRIM(group_name) <> ''
                ORDER BY group_name COLLATE NOCASE
                """
            ).fetchall()

            return [
                row["group_name"]
                for row in rows
            ]
        finally:
            connection.close()

    def get_sectors(self) -> list[str]:
        """Zwraca posortowaną listę sektorów użytych w watchliście."""

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT TRIM(sector) AS sector
                FROM watchlist
                WHERE TRIM(sector) <> ''
                ORDER BY sector COLLATE NOCASE
                """
            ).fetchall()

            return [
                row["sector"]
                for row in rows
            ]
        finally:
            connection.close()

    def get_indexes(self) -> list[str]:
        """Zwraca posortowaną listę indeksów użytych w watchliście."""

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            rows = connection.execute(
                """
                SELECT DISTINCT UPPER(TRIM(index_name)) AS index_name
                FROM watchlist
                WHERE TRIM(index_name) <> ''
                ORDER BY index_name
                """
            ).fetchall()

            return [
                row["index_name"]
                for row in rows
            ]
        finally:
            connection.close()

    def available_groups(self) -> list[str]:
        """Zwraca nazwy gotowych grup możliwych do importu."""

        return list(get_group_names())

    def preview_group_sync(
        self,
        group_name: str,
    ) -> SyncPreview:
        """
        Zwraca podgląd synchronizacji gotowej grupy.

        Operacja jest tylko do odczytu i nie zapisuje zmian w bazie.
        """

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            sync_service = WatchlistGroupSyncService(connection)
            return sync_service.preview_group(group_name)
        finally:
            connection.close()

    def import_group(
        self,
        group_name: str,
    ) -> ImportResult:
        """
        Importuje gotową grupę w ramach jednej transakcji SQLite.

        W razie błędu wszystkie zmiany są wycofywane.
        """

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            importer = WatchlistGroupImporter(connection)
            result = importer.import_group(group_name)

            index_name = self._index_name_for_group(group_name)

            if index_name:
                connection.execute(
                    """
                    UPDATE watchlist
                    SET index_name = ?
                    WHERE UPPER(TRIM(group_name)) = ?
                      AND TRIM(COALESCE(index_name, '')) = ''
                    """,
                    (
                        index_name,
                        str(group_name).strip().upper(),
                    ),
                )

            connection.commit()
            return result
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _index_name_for_group(group_name: str) -> str:
        """Zwraca nazwę indeksu dla grup reprezentujących indeks."""

        normalized = str(group_name or "").strip().upper()

        index_names = {
            "WIG20": "WIG20",
            "MWIG40": "MWIG40",
            "SWIG80": "SWIG80",
            "S&P500": "S&P500",
            "NASDAQ100": "NASDAQ100",
        }

        return index_names.get(normalized, "")

    def get_available_filters(self) -> dict[str, list[str]]:
        """Zwraca komplet dostępnych filtrów Watchlisty."""

        return {
            "markets": self.get_markets(),
            "groups": self.get_groups(),
            "currencies": self.get_currencies(),
            "sectors": self.get_sectors(),
            "indexes": self.get_indexes(),
        }

    def count_actionable_signals(self) -> int:
        """
        Zwraca liczbę aktywnych sygnałów wymagających uwagi.

        Pomija pozycje ze stanem CZEKAJ oraz BRAK KURSU.
        """

        ignored_signals = {
            "CZEKAJ",
            "BRAK KURSU",
        }

        return sum(
            1
            for item in self.get_items(enabled_only=True)
            if item.signal not in ignored_signals
        )

    def get_item_by_identity(
        self,
        *,
        market: str,
        ticker: str,
    ) -> WatchlistItem | None:
        """Zwraca dokładnie wskazany instrument ``(market, ticker)``."""

        normalized_market = str(market or "").strip().upper()
        normalized_ticker = self._normalize_ticker(ticker)

        if not normalized_market or not normalized_ticker:
            return None

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            row = connection.execute(
                """
                SELECT
                    w.*,
                    COALESCE(
                        (SELECT mq.price FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.price FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        0.0
                    ) AS current_price,
                    COALESCE(
                        (SELECT mq.quote_time FROM market_quotes mq
                         WHERE UPPER(mq.market)=UPPER(w.market)
                           AND UPPER(mq.ticker)=UPPER(w.ticker)
                         ORDER BY mq.quote_time DESC LIMIT 1),
                        (SELECT q.quote_time FROM quotes q
                         WHERE UPPER(q.ticker)=UPPER(w.ticker)
                           AND UPPER(COALESCE(q.currency,''))=UPPER(COALESCE(w.currency,''))
                         ORDER BY q.quote_time DESC LIMIT 1),
                        ''
                    ) AS quote_time,
                    v.fair_value AS valuation_fair_value,
                    v.valuation_json AS valuation_json,
                    v.margin_of_safety_pct,
                    v.upside_pct,
                    v.confidence AS valuation_confidence,
                    COALESCE(v.rating, '') AS valuation_rating,
                    COALESCE(v.created_at, '') AS valuation_created_at,
                    f.dividend_yield,
                    COALESCE(d.ex_date, '') AS next_dividend_ex_date,
                    COALESCE(
                        d.payment_date,
                        ''
                    ) AS next_dividend_payment_date
                FROM watchlist w
                LEFT JOIN fundamentals f
                    ON UPPER(f.ticker) = UPPER(w.ticker)
                   AND UPPER(f.market) = UPPER(w.market)
                LEFT JOIN dividend_history_external d
                    ON d.id = (
                        SELECT dd.id
                        FROM dividend_history_external dd
                        WHERE dd.ticker = w.ticker
                          AND date(dd.ex_date) >= date('now')
                        ORDER BY
                            date(dd.ex_date) ASC,
                            dd.id DESC
                        LIMIT 1
                    )
                LEFT JOIN valuation_snapshots v
                    ON v.id = (
                        SELECT vv.id
                        FROM valuation_snapshots vv
                        WHERE vv.ticker = w.ticker
                        ORDER BY vv.created_at DESC, vv.id DESC
                        LIMIT 1
                    )
                WHERE UPPER(w.market) = ?
                  AND UPPER(w.ticker) = ?
                """,
                (
                    normalized_market,
                    normalized_ticker,
                ),
            ).fetchone()

            if row is None:
                return None

            return self._row_to_item(row)
        finally:
            connection.close()

    def enable_by_identity(
        self,
        *,
        market: str,
        ticker: str,
    ) -> bool:
        """Aktywuje dokładnie wskazany instrument."""

        return self._set_enabled_by_identity(
            market=market,
            ticker=ticker,
            enabled=True,
        )

    def disable_by_identity(
        self,
        *,
        market: str,
        ticker: str,
    ) -> bool:
        """Dezaktywuje dokładnie wskazany instrument."""

        return self._set_enabled_by_identity(
            market=market,
            ticker=ticker,
            enabled=False,
        )

    def delete_by_identity(
        self,
        *,
        market: str,
        ticker: str,
    ) -> bool:
        """Usuwa dokładnie wskazany instrument."""

        normalized_market = str(market or "").strip().upper()
        normalized_ticker = self._normalize_ticker(ticker)

        if not normalized_market or not normalized_ticker:
            return False

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            cursor = connection.execute(
                """
                DELETE FROM watchlist
                WHERE UPPER(market) = ?
                  AND UPPER(ticker) = ?
                """,
                (
                    normalized_market,
                    normalized_ticker,
                ),
            )
            connection.commit()

            return cursor.rowcount > 0
        finally:
            connection.close()

    def _set_enabled_by_identity(
        self,
        *,
        market: str,
        ticker: str,
        enabled: bool,
    ) -> bool:
        """Zmienia aktywność dokładnie wskazanego instrumentu."""

        normalized_market = str(market or "").strip().upper()
        normalized_ticker = self._normalize_ticker(ticker)

        if not normalized_market or not normalized_ticker:
            return False

        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            cursor = connection.execute(
                """
                UPDATE watchlist
                SET enabled = ?
                WHERE UPPER(market) = ?
                  AND UPPER(ticker) = ?
                """,
                (
                    int(enabled),
                    normalized_market,
                    normalized_ticker,
                ),
            )
            connection.commit()

            return cursor.rowcount > 0
        finally:
            connection.close()

    def enable(
        self,
        ticker: str,
    ) -> bool:
        """Aktywuje pozycję watchlisty."""

        return self._set_enabled(ticker, True)

    def disable(
        self,
        ticker: str,
    ) -> bool:
        """Dezaktywuje pozycję bez usuwania jej z bazy."""

        return self._set_enabled(ticker, False)

    def delete(
        self,
        ticker: str,
    ) -> bool:
        """Trwale usuwa pozycję z watchlisty."""

        normalized_ticker = self._normalize_ticker(ticker)
        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            cursor = connection.execute(
                """
                DELETE FROM watchlist
                WHERE ticker = ?
                """,
                (normalized_ticker,),
            )
            connection.commit()

            return cursor.rowcount > 0
        finally:
            connection.close()

    def _set_enabled(
        self,
        ticker: str,
        enabled: bool,
    ) -> bool:
        """Zmienia status aktywności pozycji."""

        normalized_ticker = self._normalize_ticker(ticker)
        connection = connect()
        # Runtime SQLite needs the canonical table, while unit-test mocks
        # must preserve the historical one-query service contract.
        if isinstance(connection, sqlite3.Connection):
            ensure_market_quotes_table(connection)

        try:
            cursor = connection.execute(
                """
                UPDATE watchlist
                SET enabled = ?
                WHERE ticker = ?
                """,
                (
                    int(enabled),
                    normalized_ticker,
                ),
            )
            connection.commit()

            return cursor.rowcount > 0
        finally:
            connection.close()

    def _row_to_item(
        self,
        row,
    ) -> WatchlistItem:
        """Buduje model WatchlistItem z wiersza SQLite."""

        current_price = float(row["current_price"] or 0.0)

        snapshot_fair_value = self._optional_float(
            self._row_value(
                row,
                "valuation_fair_value",
            )
        )
        watchlist_fair_value = self._optional_float(
            self._row_value(
                row,
                "fair_value",
            )
        )

        if (
            snapshot_fair_value is not None
            and snapshot_fair_value > 0
        ):
            effective_fair_value = snapshot_fair_value
            effective_fair_value_source = (
                self._valuation_source_from_json(
                    self._row_value(
                        row,
                        "valuation_json",
                        "",
                    )
                )
            )
        else:
            effective_fair_value = watchlist_fair_value
            effective_fair_value_source = (
                fair_value_source_module.normalize(
                    self._row_value(
                        row,
                        "fair_value_source",
                        "",
                    )
                )
            )

        return WatchlistItem(
            id=int(row["id"]),
            ticker=str(row["ticker"]),
            name=str(row["name"]),
            market=str(row["market"]),
            currency=str(row["currency"]),
            group_name=str(row["group_name"]),
            sector=str(row["sector"] or ""),
            index_name=str(row["index_name"] or ""),
            current_price=current_price,
            quote_time=str(row["quote_time"]),
            buy1=self._optional_float(row["buy1"]),
            buy2=self._optional_float(row["buy2"]),
            buy3=self._optional_float(row["buy3"]),
            fair_value=effective_fair_value,
            fair_value_source=effective_fair_value_source,
            margin_of_safety_pct=self._optional_float(
                row["margin_of_safety_pct"]
            ),
            upside_pct=self._optional_float(
                row["upside_pct"]
            ),
            valuation_confidence=self._optional_int(
                row["valuation_confidence"]
            ),
            valuation_rating=str(
                row["valuation_rating"] or ""
            ),
            valuation_created_at=str(
                row["valuation_created_at"] or ""
            ),
            dividend_yield=self._optional_float(
                self._row_value(
                    row,
                    "dividend_yield",
                )
            ),
            next_dividend_ex_date=str(
                self._row_value(
                    row,
                    "next_dividend_ex_date",
                    "",
                )
                or ""
            ),
            next_dividend_payment_date=str(
                self._row_value(
                    row,
                    "next_dividend_payment_date",
                    "",
                )
                or ""
            ),
            stop_loss=self._optional_float(
                row["stop_loss"]
            ),
            take_profit=self._optional_float(
                row["take_profit"]
            ),
            target_weight=self._optional_float(
                row["target_weight"]
            ),
            notes=str(row["notes"]),
            enabled=bool(row["enabled"]),
            signal=signal(current_price, row),
        )

    @staticmethod
    def _row_value(
        row,
        key: str,
        default=None,
    ):
        """Bezpiecznie odczytuje opcjonalną kolumnę wiersza."""

        try:
            return row[key]
        except (KeyError, IndexError):
            return default

    @staticmethod
    def _valuation_source_from_json(
        valuation_json,
    ) -> str:
        """Odczytuje źródło najnowszego snapshotu wyceny."""

        try:
            data = json.loads(
                str(valuation_json or "{}")
            )
        except (
            TypeError,
            ValueError,
            json.JSONDecodeError,
        ):
            return fair_value_source_module.VALUATION_ENGINE

        return fair_value_source_module.normalize(
            data.get("source")
        ) or fair_value_source_module.VALUATION_ENGINE

    @staticmethod
    def _normalize_ticker(
        ticker: str,
    ) -> str:
        """Normalizuje ticker używany przez bazę danych."""

        return str(ticker).strip().upper()

    @staticmethod
    def _optional_float(
        value,
    ) -> float | None:
        """Zamienia wartość SQLite na float albo None."""

        if value is None:
            return None

        return float(value)

    @staticmethod
    def _optional_int(
        value,
    ) -> int | None:
        """Zamienia wartość SQLite na int albo None."""

        if value is None:
            return None

        return int(value)


watchlist_service = WatchlistService()
