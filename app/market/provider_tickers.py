from __future__ import annotations


def resolve_provider_ticker(
    ticker: str,
    ticker_full: str = "",
    market: str = "",
) -> str:
    """Return a yfinance-compatible ticker using existing instrument columns."""
    ticker = (ticker or "").strip().upper()
    ticker_full = (ticker_full or "").strip().upper()
    market = (market or "").strip().upper()

    # XTB uses GOOGC for Alphabet class C, while Yahoo Finance uses GOOG.
    if ticker == "GOOGC" or ticker_full == "GOOGC.US":
        return "GOOG"

    # CCC S.A. was renamed to MODIVO S.A.; GPW ticker changed to MDV.
    # Accept stale historical CCC identifiers defensively.
    if ticker == "CCC" or ticker_full in {"CCC.PL", "CCC.WA"}:
        return "MDV.WA"

    # Historical/stale local WIG20 rows may still use EBS.
    # Current GPW designation for Erste Bank Polska is EBP.
    if (
        ticker == "EBS"
        and (market in {"GPW", "POLAND", "PL"} or not market)
    ) or ticker_full in {"EBS.PL", "EBS.WA"}:
        return "EBP.WA"

    # XTB exports usually contain symbols such as DNP.PL, MSFT.US or CEBS.DE.
    if ticker_full:
        if ticker_full.endswith(".PL"):
            return ticker_full[:-3] + ".WA"
        if ticker_full.endswith(".US"):
            return ticker_full[:-3]
        if ticker_full.endswith(".DE"):
            return ticker_full[:-3] + ".DE"

    if market in {"GPW", "POLAND", "PL"}:
        return ticker if ticker.endswith(".WA") else ticker + ".WA"

    if market in {"USA", "US", "NASDAQ", "NYSE"}:
        provider_ticker = ticker.removesuffix(".US")
        return provider_ticker.replace(".", "-")

    if market in {"GERMANY", "DE", "XETRA"}:
        return ticker if ticker.endswith(".DE") else ticker + ".DE"

    # ETFs and unusual symbols may already be provider-ready.
    return ticker_full or ticker
