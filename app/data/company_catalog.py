"""Centralny katalog metadanych spółek używanych przez Inwestora 4.0."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CompanyInfo:
    """Podstawowe, współdzielone metadane jednej spółki."""

    ticker: str
    name: str
    market: str
    currency: str
    country: str
    sector: str
    industry: str
    aliases: tuple[str, ...] = ()


def normalize_ticker(ticker: str) -> str:
    """Normalizuje symbol spółki do formatu używanego w katalogu."""

    return str(ticker).strip().upper()


_COMPANIES = (
    CompanyInfo("ALE", "Allegro.eu", "GPW", "PLN", "Polska", "Consumer Cyclical", "Internet Retail"),
    CompanyInfo("DNP", "Dino Polska", "GPW", "PLN", "Polska", "Consumer Defensive", "Grocery Stores"),
    CompanyInfo("PZU", "PZU", "GPW", "PLN", "Polska", "Financial Services", "Insurance - Diversified"),
    CompanyInfo("PKO", "PKO Bank Polski", "GPW", "PLN", "Polska", "Financial Services", "Banks - Regional"),
    CompanyInfo("PEO", "Bank Pekao", "GPW", "PLN", "Polska", "Financial Services", "Banks - Regional"),
    CompanyInfo("KGH", "KGHM Polska Miedź", "GPW", "PLN", "Polska", "Basic Materials", "Copper"),
    CompanyInfo("CDR", "CD Projekt", "GPW", "PLN", "Polska", "Communication Services", "Electronic Gaming & Multimedia"),
    CompanyInfo("CCC", "CCC", "GPW", "PLN", "Polska", "Consumer Cyclical", "Footwear & Accessories"),
    CompanyInfo("ACP", "Asseco Poland", "GPW", "PLN", "Polska", "Technology", "Information Technology Services"),
    CompanyInfo("OPL", "Orange Polska", "GPW", "PLN", "Polska", "Communication Services", "Telecom Services"),
    CompanyInfo("AAPL", "Apple", "USA", "USD", "USA", "Technology", "Consumer Electronics"),
    CompanyInfo("MSFT", "Microsoft", "USA", "USD", "USA", "Technology", "Software - Infrastructure"),
    CompanyInfo("NVDA", "NVIDIA", "USA", "USD", "USA", "Technology", "Semiconductors"),
    CompanyInfo("AMZN", "Amazon", "USA", "USD", "USA", "Consumer Cyclical", "Internet Retail"),
    CompanyInfo("GOOGL", "Alphabet", "USA", "USD", "USA", "Communication Services", "Internet Content & Information", ("GOOG", "GOOGC")),
    CompanyInfo("META", "Meta Platforms", "USA", "USD", "USA", "Communication Services", "Internet Content & Information"),
    CompanyInfo("BRK.B", "Berkshire Hathaway", "USA", "USD", "USA", "Financial Services", "Insurance - Diversified", ("BRK-B",)),
    CompanyInfo("JNJ", "Johnson & Johnson", "USA", "USD", "USA", "Healthcare", "Drug Manufacturers - General"),
    CompanyInfo("JPM", "JPMorgan Chase", "USA", "USD", "USA", "Financial Services", "Banks - Diversified"),
    CompanyInfo("V", "Visa", "USA", "USD", "USA", "Financial Services", "Credit Services"),
)


def _build_lookup() -> dict[str, CompanyInfo]:
    lookup: dict[str, CompanyInfo] = {}

    for company in _COMPANIES:
        for symbol in (company.ticker, *company.aliases):
            normalized = normalize_ticker(symbol)
            if not normalized:
                raise ValueError(f"Pusty ticker lub alias dla spółki {company.name!r}.")

            existing = lookup.get(normalized)
            if existing is not None and existing != company:
                raise ValueError(f"Ticker lub alias {normalized!r} występuje więcej niż raz.")

            lookup[normalized] = company

    return lookup


_COMPANY_LOOKUP = _build_lookup()


def get_company(ticker: str) -> CompanyInfo | None:
    """Zwraca metadane spółki albo ``None``, gdy symbol jest nieznany."""

    return _COMPANY_LOOKUP.get(normalize_ticker(ticker))


def has_company(ticker: str) -> bool:
    """Sprawdza, czy ticker lub jego alias występuje w katalogu."""

    return get_company(ticker) is not None


def get_sector(ticker: str) -> str:
    """Zwraca sektor spółki albo pusty tekst dla nieznanego symbolu."""

    company = get_company(ticker)
    return company.sector if company is not None else ""


def get_industry(ticker: str) -> str:
    """Zwraca branżę spółki albo pusty tekst dla nieznanego symbolu."""

    company = get_company(ticker)
    return company.industry if company is not None else ""
