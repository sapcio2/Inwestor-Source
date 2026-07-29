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
            company.ticker
            for company in companies
        )

        added = 0
        updated = 0
        skipped = 0
        rows_to_save = []

        for company in companies:
            ticker = self._normalize_ticker(company.ticker)
            current = existing.get(ticker)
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
                    str(company.market).strip().upper(),
                    str(company.currency).strip().upper(),
                    str(definition.name).strip(),
                    str(catalog_sector).strip(),
                )
            )

        if rows_to_save:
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
                ON CONFLICT(ticker) DO UPDATE SET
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
        tickers,
    ) -> dict[str, object]:
        """Pobiera wszystkie istniejące rekordy grupy jednym zapytaniem."""

        normalized_tickers = tuple(
            dict.fromkeys(
                self._normalize_ticker(ticker)
                for ticker in tickers
                if self._normalize_ticker(ticker)
            )
        )

        if not normalized_tickers:
            return {}

        placeholders = ", ".join(
            "?"
            for _ in normalized_tickers
        )

        rows = self.connection.execute(
            f"""
            SELECT
                ticker,
                name,
                market,
                currency,
                group_name,
                sector
            FROM watchlist
            WHERE ticker IN ({placeholders})
            """,
            normalized_tickers,
        ).fetchall()

        return {
            self._normalize_ticker(row["ticker"]): row
            for row in rows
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
