"""Transakcyjny importer gotowych grup do Watchlisty."""

from dataclasses import dataclass
from typing import Protocol

from app.data.company_catalog import get_company
from app.data.watchlist_groups import get_group
from app.data.watchlist_groups.models import GroupDefinition


class DatabaseConnection(Protocol):
    """Minimalny interfejs połączenia SQLite używany przez importer."""

    def execute(self, sql: str, parameters=()):
        ...

    def executemany(self, sql: str, parameters):
        ...


@dataclass(frozen=True, slots=True)
class ImportResult:
    """Podsumowanie importu jednej grupy Watchlisty."""

    group_name: str
    added: int
    updated: int
    skipped: int

    @property
    def total(self) -> int:
        return self.added + self.updated + self.skipped


class WatchlistGroupImporter:
    """
    Importuje katalogową grupę przez jedno połączenie SQLite.

    Importer nie zatwierdza ani nie wycofuje transakcji. Zarządzanie
    transakcją należy do WatchlistService.
    """

    def __init__(self, connection: DatabaseConnection) -> None:
        self.connection = connection

    def import_group(self, group_name: str) -> ImportResult:
        """Importuje grupę wskazaną nazwą z centralnego rejestru."""

        return self.import_definition(get_group(group_name))

    def import_definition(
        self,
        definition: GroupDefinition,
    ) -> ImportResult:
        """
        Dodaje brakujące spółki i aktualizuje wyłącznie metadane.

        Pola inwestora nie występują w klauzuli aktualizującej,
        dlatego pozostają nienaruszone.
        """

        companies = tuple(definition.companies)

        if not companies:
            return ImportResult(
                group_name=definition.name,
                added=0,
                updated=0,
                skipped=0,
            )

        existing = self._load_existing(
            (company.market, company.ticker)
            for company in companies
        )

        added = 0
        updated = 0
        skipped = 0
        rows_to_save = []

        for company in companies:
            ticker = self._normalize_ticker(company.ticker)
            market = self._normalize_market(company.market)
            current = existing.get((market, ticker))
            company_info = get_company(ticker)
            catalog_sector = (
                company_info.sector
                if company_info is not None
                else ""
            )

            if current is None:
                added += 1
            elif self._requires_update(
                current=current,
                group_name=definition.name,
                catalog_name=company.name,
                catalog_market=company.market,
                catalog_currency=company.currency,
                catalog_sector=catalog_sector,
            ):
                updated += 1
            else:
                skipped += 1
                continue

            rows_to_save.append(
                (
                    ticker,
                    str(company.name).strip() or ticker,
                    market,
                    str(company.currency).strip().upper(),
                    str(definition.name).strip(),
                    str(catalog_sector).strip(),
                )
            )

        if rows_to_save:
            for (
                ticker,
                _name,
                market,
                _currency,
                _group_name,
                _sector,
            ) in rows_to_save:
                self.connection.execute(
                    """
                    UPDATE watchlist
                    SET market = ?
                    WHERE UPPER(ticker) = ?
                      AND TRIM(COALESCE(market, '')) = ''
                      AND NOT EXISTS (
                          SELECT 1
                          FROM watchlist AS existing
                          WHERE UPPER(existing.market) = ?
                            AND UPPER(existing.ticker) = ?
                      )
                    """,
                    (
                        market,
                        ticker,
                        market,
                        ticker,
                    ),
                )

            self.connection.executemany(
                """
                INSERT INTO watchlist(
                    ticker,
                    name,
                    market,
                    currency,
                    group_name,
                    sector
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(market, ticker) DO UPDATE SET
                    name = CASE
                        WHEN TRIM(watchlist.name) = ''
                        THEN excluded.name
                        ELSE watchlist.name
                    END,
                    market = CASE
                        WHEN TRIM(watchlist.market) = ''
                        THEN excluded.market
                        ELSE watchlist.market
                    END,
                    currency = CASE
                        WHEN TRIM(watchlist.currency) = ''
                        THEN excluded.currency
                        ELSE watchlist.currency
                    END,
                    group_name = excluded.group_name,
                    sector = CASE
                        WHEN TRIM(watchlist.sector) = ''
                        THEN excluded.sector
                        ELSE watchlist.sector
                    END
                """,
                rows_to_save,
            )

        return ImportResult(
            group_name=definition.name,
            added=added,
            updated=updated,
            skipped=skipped,
        )

    def _load_existing(
        self,
        identities,
    ) -> dict[tuple[str, str], object]:
        """Pobiera istniejące rekordy według ``(market, ticker)``."""

        normalized = tuple(
            dict.fromkeys(
                (
                    self._normalize_market(market),
                    self._normalize_ticker(ticker),
                )
                for market, ticker in identities
                if (
                    self._normalize_market(market)
                    and self._normalize_ticker(ticker)
                )
            )
        )
        if not normalized:
            return {}

        conditions = " OR ".join(
            "(UPPER(market) = ? AND UPPER(ticker) = ?)"
            for _ in normalized
        )
        parameters = tuple(
            value for identity in normalized for value in identity
        )

        ticker_placeholders = ", ".join(
            "?"
            for _ in normalized
        )
        ticker_parameters = tuple(
            ticker
            for _, ticker in normalized
        )

        rows = self.connection.execute(
            f"""
            SELECT ticker, name, market, currency, group_name, sector
            FROM watchlist
            WHERE {conditions}
               OR (
                    TRIM(COALESCE(market, '')) = ''
                    AND UPPER(ticker) IN ({ticker_placeholders})
               )
            """,
            parameters + ticker_parameters,
        ).fetchall()

        result = {
            (
                self._normalize_market(row["market"]),
                self._normalize_ticker(row["ticker"]),
            ): row
            for row in rows
        }

        blank_market_by_ticker = {
            self._normalize_ticker(row["ticker"]): row
            for row in rows
            if not self._normalize_market(row["market"])
        }

        for market, ticker in normalized:
            result.setdefault(
                (market, ticker),
                blank_market_by_ticker.get(ticker),
            )

        return {
            identity: row
            for identity, row in result.items()
            if row is not None
        }

    @staticmethod
    def _requires_update(
        *,
        current,
        group_name: str,
        catalog_name: str,
        catalog_market: str,
        catalog_currency: str,
        catalog_sector: str,
    ) -> bool:
        """Sprawdza, czy import zmieni metadane istniejącej pozycji."""

        current_name = str(current["name"]).strip()
        current_market = str(current["market"]).strip()
        current_currency = str(current["currency"]).strip()
        current_group = str(current["group_name"]).strip()
        current_sector = str(current["sector"]).strip()

        return any(
            (
                not current_name and bool(str(catalog_name).strip()),
                not current_market and bool(str(catalog_market).strip()),
                not current_currency and bool(str(catalog_currency).strip()),
                not current_sector and bool(str(catalog_sector).strip()),
                current_group != str(group_name).strip(),
            )
        )

    @staticmethod
    def _normalize_ticker(ticker: str) -> str:
        return str(ticker).strip().upper()

    @staticmethod
    def _normalize_market(market: str) -> str:
        return str(market).strip().upper()
