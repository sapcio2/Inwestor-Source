"""
Watchlist Service
=================

Jedyny punkt dostępu warstwy interfejsu
do danych Watchlist 2.0.

Na tym etapie serwis wyłącznie odczytuje istniejącą
tabelę watchlist i aktualne notowania.
"""

from dataclasses import dataclass

from app.database.db import connect
from app.services.watchlist import signal


@dataclass(frozen=True, slots=True)
class WatchlistItem:
    """Pojedyncza spółka znajdująca się na aktywnej watchliście."""

    id: int

    ticker: str
    name: str
    market: str
    currency: str

    current_price: float
    quote_time: str

    buy1: float | None
    buy2: float | None
    buy3: float | None

    stop_loss: float | None
    take_profit: float | None
    target_weight: float | None

    notes: str
    enabled: bool
    signal: str


class WatchlistService:
    """Udostępnia dane Watchlist 2.0."""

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

        try:
            where_clause = ""

            if enabled_only:
                where_clause = "WHERE w.enabled = 1"

            rows = connection.execute(
                f"""
                SELECT
                    w.*,
                    COALESCE(q.price, 0.0) AS current_price,
                    COALESCE(q.quote_time, '') AS quote_time
                FROM watchlist w
                LEFT JOIN quotes q
                    ON q.ticker = w.ticker
                {where_clause}
                ORDER BY w.ticker
                """
            ).fetchall()

            items: list[WatchlistItem] = []

            for row in rows:
                current_price = float(row["current_price"] or 0.0)

                items.append(
                    WatchlistItem(
                        id=int(row["id"]),
                        ticker=str(row["ticker"]),
                        name=str(row["name"]),
                        market=str(row["market"]),
                        currency=str(row["currency"]),
                        current_price=current_price,
                        quote_time=str(row["quote_time"]),
                        buy1=self._optional_float(row["buy1"]),
                        buy2=self._optional_float(row["buy2"]),
                        buy3=self._optional_float(row["buy3"]),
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
                )

            return items
        finally:
            connection.close()

    @staticmethod
    def _optional_float(value) -> float | None:
        """Zamienia wartość SQLite na float albo None."""

        if value is None:
            return None

        return float(value)


watchlist_service = WatchlistService()
