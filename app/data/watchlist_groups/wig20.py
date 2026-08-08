"""Skład indeksu WIG20 obowiązujący w lipcu 2026 roku."""

from app.data.watchlist_groups.models import (
    GroupCompany,
    GroupDefinition,
)


WIG20 = GroupDefinition(
    name="WIG20",
    companies=(
        GroupCompany("ALR", "Alior Bank", "GPW", "PLN"),
        GroupCompany("ALE", "Allegro", "GPW", "PLN"),
        GroupCompany("BDX", "Budimex", "GPW", "PLN"),
        GroupCompany("CDR", "CD Projekt", "GPW", "PLN"),
        GroupCompany("DNP", "Dino Polska", "GPW", "PLN"),
        GroupCompany("EBP", "Erste Bank Polska", "GPW", "PLN"),
        GroupCompany("KTY", "Grupa Kęty", "GPW", "PLN"),
        GroupCompany("KGH", "KGHM", "GPW", "PLN"),
        GroupCompany("KRU", "Kruk", "GPW", "PLN"),
        GroupCompany("LPP", "LPP", "GPW", "PLN"),
        GroupCompany("MBK", "mBank", "GPW", "PLN"),
        GroupCompany("MDV", "Modivo", "GPW", "PLN"),
        GroupCompany("PEO", "Bank Pekao", "GPW", "PLN"),
        GroupCompany("PCO", "Pepco Group", "GPW", "PLN"),
        GroupCompany("PGE", "PGE", "GPW", "PLN"),
        GroupCompany("PKN", "ORLEN", "GPW", "PLN"),
        GroupCompany("PKO", "PKO BP", "GPW", "PLN"),
        GroupCompany("PZU", "PZU", "GPW", "PLN"),
        GroupCompany("TPE", "Tauron Polska Energia", "GPW", "PLN"),
        GroupCompany("ZAB", "Żabka Group", "GPW", "PLN"),
    ),
)
