"""Bezpieczny importer gotowych grup do Watchlisty."""

from dataclasses import dataclass
from typing import Protocol

from app.data.watchlist_groups import get_group
from app.data.watchlist_groups.models import GroupDefinition


class WatchlistGateway(Protocol):
    """Minimalny interfejs wymagany przez importer."""

    def get_item(self, ticker: str):
        ...

    def save_item(self, **data):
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
    """Importuje katalogową grupę bez utraty ustawień użytkownika."""

    def __init__(self, watchlist_service: WatchlistGateway) -> None:
        self.watchlist_service = watchlist_service

    def import_group(self, group_name: str) -> ImportResult:
        """Importuje grupę wskazaną nazwą z centralnego rejestru."""

        return self.import_definition(get_group(group_name))

    def import_definition(
        self,
        definition: GroupDefinition,
    ) -> ImportResult:
        """Dodaje brakujące spółki i przypisuje istniejące do grupy."""

        added = 0
        updated = 0
        skipped = 0

        for company in definition.companies:
            current = self.watchlist_service.get_item(company.ticker)

            if current is None:
                self.watchlist_service.save_item(
                    ticker=company.ticker,
                    name=company.name,
                    market=company.market,
                    currency=company.currency,
                    group_name=definition.name,
                    enabled=True,
                )
                added += 1
                continue

            merged_data = self._merge_existing(
                current,
                definition.name,
                company.name,
                company.market,
                company.currency,
            )

            if not self._requires_update(current, merged_data):
                skipped += 1
                continue

            self.watchlist_service.save_item(**merged_data)
            updated += 1

        return ImportResult(
            group_name=definition.name,
            added=added,
            updated=updated,
            skipped=skipped,
        )

    @staticmethod
    def _merge_existing(
        current,
        group_name: str,
        catalog_name: str,
        catalog_market: str,
        catalog_currency: str,
    ) -> dict[str, object]:
        """Buduje zapis zachowujący wszystkie ustawienia inwestora."""

        return {
            "ticker": current.ticker,
            "name": str(current.name).strip() or catalog_name,
            "market": str(current.market).strip() or catalog_market,
            "currency": str(current.currency).strip() or catalog_currency,
            "group_name": group_name,
            "buy1": current.buy1,
            "buy2": current.buy2,
            "buy3": current.buy3,
            "fair_value": current.fair_value,
            "fair_value_source": current.fair_value_source,
            "stop_loss": current.stop_loss,
            "take_profit": current.take_profit,
            "target_weight": current.target_weight,
            "notes": current.notes,
            "enabled": current.enabled,
        }

    @staticmethod
    def _requires_update(
        current,
        merged_data: dict[str, object],
    ) -> bool:
        """Sprawdza, czy import rzeczywiście zmieni rekord."""

        compared_fields = (
            "name",
            "market",
            "currency",
            "group_name",
        )

        return any(
            getattr(current, field) != merged_data[field]
            for field in compared_fields
        )
