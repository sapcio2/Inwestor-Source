"""Modele definicji gotowych grup Watchlisty."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GroupCompany:
    """Spółka należąca do gotowej grupy Watchlisty."""

    ticker: str
    name: str
    market: str
    currency: str


@dataclass(frozen=True, slots=True)
class GroupDefinition:
    """Definicja importowalnej grupy Watchlisty."""

    name: str
    companies: tuple[GroupCompany, ...]
