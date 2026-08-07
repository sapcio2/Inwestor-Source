from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class FinancialStatementTarget:
    market: str
    ticker: str
    name: str = ""
    provider_ticker: str = ""
    currency: str = ""


class FinancialStatementProvider(Protocol):
    name: str

    def fetch(
        self,
        target: FinancialStatementTarget,
        *,
        known_periods: set[tuple[str, str]] | None = None,
    ) -> list[dict[str, Any]]:
        """Return normalized annual/quarterly reports for a target."""


class NoopFinancialStatementProvider:
    """Safe provider used until an external data source is configured."""

    name = "NOOP"

    def fetch(
        self,
        target: FinancialStatementTarget,
        *,
        known_periods: set[tuple[str, str]] | None = None,
    ) -> list[dict[str, Any]]:
        return []
