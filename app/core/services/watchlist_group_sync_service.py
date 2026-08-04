"""Podgląd synchronizacji gotowych grup Watchlisty.

RC1.27.2a.1
------------

Moduł porównuje definicję gotowej grupy z aktualną tabelą ``watchlist``.
Nie zapisuje żadnych zmian w bazie danych.

Wynik dzieli instrumenty definicji na:
- ADD       — brak instrumentu w Watchliście,
- UPDATE    — importer musiałby uzupełnić dane lub zmienić nazwę grupy,
- UNCHANGED — obecny wpis nie wymaga zmian zgodnych z importerem.

Celowo nie raportujemy jeszcze instrumentów usuniętych z definicji grupy.
Tabela Watchlisty nie przechowuje obecnie bezpiecznej informacji o źródle
wpisu, więc nie można odróżnić pozycji importowanych od dodanych ręcznie.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from app.data.company_catalog import get_company
from app.data.watchlist_groups import get_group
from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


STATUS_ADD: Final[str] = "ADD"
STATUS_UPDATE: Final[str] = "UPDATE"
STATUS_UNCHANGED: Final[str] = "UNCHANGED"


@dataclass(frozen=True, slots=True)
class SyncCompany:
    """Wynik porównania pojedynczej spółki z definicji grupy."""

    ticker: str
    name: str
    market: str
    currency: str
    status: str
    changed_fields: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SyncPreview:
    """Niemodyfikujący bazę raport porównania jednej grupy."""

    group_name: str
    companies: tuple[SyncCompany, ...]

    @property
    def total(self) -> int:
        return len(self.companies)

    @property
    def added(self) -> int:
        return self._count_status(STATUS_ADD)

    @property
    def updated(self) -> int:
        return self._count_status(STATUS_UPDATE)

    @property
    def unchanged(self) -> int:
        return self._count_status(STATUS_UNCHANGED)

    @property
    def to_add(self) -> tuple[SyncCompany, ...]:
        return self._companies_with_status(STATUS_ADD)

    @property
    def to_update(self) -> tuple[SyncCompany, ...]:
        return self._companies_with_status(STATUS_UPDATE)

    @property
    def already_present(self) -> tuple[SyncCompany, ...]:
        return self._companies_with_status(STATUS_UNCHANGED)

    def _count_status(self, status: str) -> int:
        return sum(
            company.status == status
            for company in self.companies
        )

    def _companies_with_status(
        self,
        status: str,
    ) -> tuple[SyncCompany, ...]:
        return tuple(
            company
            for company in self.companies
            if company.status == status
        )


class WatchlistGroupSyncService:
    """Buduje podgląd synchronizacji bez zapisywania zmian."""

    def __init__(self, connection):
        self.connection = connection

    def preview_group(self, group_name: str) -> SyncPreview:
        """Pobiera definicję grupy z rejestru i tworzy podgląd."""

        return self.preview_definition(get_group(group_name))

    def preview_definition(
        self,
        definition: GroupDefinition,
    ) -> SyncPreview:
        """Porównuje przekazaną definicję z tabelą ``watchlist``."""

        existing_by_identity = self._load_existing_rows()

        companies = tuple(
            self._compare_company(
                definition.name,
                company,
                existing_by_identity.get(
                    (
                        self._normalize_upper(company.market),
                        self._normalize_ticker(company.ticker),
                    )
                )
                or existing_by_identity.get(
                    (
                        "",
                        self._normalize_ticker(company.ticker),
                    )
                ),
            )
            for company in definition.companies
        )

        return SyncPreview(
            group_name=definition.name,
            companies=companies,
        )

    def _load_existing_rows(self) -> dict[tuple[str, str], object]:
        rows = self.connection.execute(
            """
            SELECT
                ticker,
                name,
                market,
                currency,
                group_name,
                sector
            FROM watchlist
            """
        ).fetchall()

        result = {
            (
                self._normalize_upper(row["market"]),
                self._normalize_ticker(row["ticker"]),
            ): row
            for row in rows
        }

        blank_market_by_ticker = {
            self._normalize_ticker(row["ticker"]): row
            for row in rows
            if not self._normalize_upper(row["market"])
        }

        for ticker, row in blank_market_by_ticker.items():
            result[("", ticker)] = row

        return result

    def _compare_company(
        self,
        group_name: str,
        company: GroupCompany,
        existing_row,
    ) -> SyncCompany:
        ticker = self._normalize_ticker(company.ticker)

        if existing_row is None:
            return SyncCompany(
                ticker=ticker,
                name=self._normalize_text(company.name) or ticker,
                market=self._normalize_upper(company.market),
                currency=self._normalize_upper(company.currency),
                status=STATUS_ADD,
            )

        changed_fields = self._changed_fields(
            group_name,
            company,
            existing_row,
        )

        return SyncCompany(
            ticker=ticker,
            name=self._normalize_text(company.name) or ticker,
            market=self._normalize_upper(company.market),
            currency=self._normalize_upper(company.currency),
            status=(
                STATUS_UPDATE
                if changed_fields
                else STATUS_UNCHANGED
            ),
            changed_fields=changed_fields,
        )

    def _changed_fields(
        self,
        group_name: str,
        company: GroupCompany,
        existing_row,
    ) -> tuple[str, ...]:
        """Odwzorowuje bezpieczne reguły obecnego importera.

        Importer:
        - uzupełnia puste pola katalogowe,
        - nie zastępuje niepustych danych katalogowych inwestora,
        - ustawia nazwę grupy na nazwę importowanej definicji.
        """

        fields: list[str] = []
        ticker = self._normalize_ticker(company.ticker)
        company_info = get_company(ticker)
        catalog_sector = (
            self._normalize_text(company_info.sector)
            if company_info is not None
            else ""
        )

        if (
            not self._normalize_text(existing_row["name"])
            and self._normalize_text(company.name)
        ):
            fields.append("name")

        if (
            not self._normalize_text(existing_row["market"])
            and self._normalize_text(company.market)
        ):
            fields.append("market")

        if (
            not self._normalize_text(existing_row["currency"])
            and self._normalize_text(company.currency)
        ):
            fields.append("currency")

        if (
            not self._normalize_text(existing_row["sector"])
            and catalog_sector
        ):
            fields.append("sector")

        if (
            self._normalize_text(existing_row["group_name"]).casefold()
            != self._normalize_text(group_name).casefold()
        ):
            fields.append("group_name")

        return tuple(fields)

    @staticmethod
    def _normalize_ticker(value: object) -> str:
        return str(value or "").strip().upper()

    @staticmethod
    def _normalize_text(value: object) -> str:
        return str(value or "").strip()

    @classmethod
    def _normalize_upper(cls, value: object) -> str:
        return cls._normalize_text(value).upper()
