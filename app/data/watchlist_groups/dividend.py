"""Wybrane duże amerykańskie spółki dywidendowe."""

from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


DIVIDEND = GroupDefinition(
    name="Dividend",
    companies=(
        GroupCompany("JNJ", "Johnson & Johnson", "USA", "USD"),
        GroupCompany("PG", "Procter & Gamble", "USA", "USD"),
        GroupCompany("KO", "Coca-Cola", "USA", "USD"),
        GroupCompany("PEP", "PepsiCo", "USA", "USD"),
        GroupCompany("MCD", "McDonald's", "USA", "USD"),
        GroupCompany("WMT", "Walmart", "USA", "USD"),
        GroupCompany("HD", "Home Depot", "USA", "USD"),
        GroupCompany("LOW", "Lowe's", "USA", "USD"),
        GroupCompany("ABBV", "AbbVie", "USA", "USD"),
        GroupCompany("MRK", "Merck", "USA", "USD"),
        GroupCompany("CVX", "Chevron", "USA", "USD"),
        GroupCompany("XOM", "Exxon Mobil", "USA", "USD"),
        GroupCompany("O", "Realty Income", "USA", "USD"),
        GroupCompany("VZ", "Verizon Communications", "USA", "USD"),
        GroupCompany("T", "AT&T", "USA", "USD"),
        GroupCompany("IBM", "IBM", "USA", "USD"),
        GroupCompany("TXN", "Texas Instruments", "USA", "USD"),
        GroupCompany("PM", "Philip Morris International", "USA", "USD"),
        GroupCompany("MO", "Altria Group", "USA", "USD"),
        GroupCompany("NEE", "NextEra Energy", "USA", "USD"),
    ),
)
