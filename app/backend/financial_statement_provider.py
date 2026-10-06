from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Protocol
from urllib.parse import urlencode
from urllib.request import Request, urlopen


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
    name = "NOOP"

    def fetch(
        self,
        target: FinancialStatementTarget,
        *,
        known_periods: set[tuple[str, str]] | None = None,
    ) -> list[dict[str, Any]]:
        return []


YahooTransport = Callable[[str, float], dict[str, Any]]



def yahoo_symbol(target: FinancialStatementTarget) -> str:
    """Return a Yahoo-compatible Financial Statements symbol.

    Provider tickers in the Inwestor universe may come from XTB conventions:
    GPW ``.PL`` and USA ``.US``. Yahoo expects ``.WA`` for GPW and no ``.US``
    suffix for US equities. The logical Inwestor ticker is never modified.
    """
    override = str(target.provider_ticker or "").strip().upper()
    ticker = str(target.ticker or "").strip().upper()
    market = str(target.market or "").strip().upper()

    if not ticker:
        raise ValueError("ticker is required")

    def _usa_symbol(value: str) -> str:
        symbol = value[:-3] if value.endswith(".US") else value
        symbol = symbol.rstrip(".")
        aliases = {
            "GOOGC": "GOOG",
            "BRK.B": "BRK-B",
            "BF.B": "BF-B",
        }
        return aliases.get(symbol, symbol)

    if market == "USA":
        return _usa_symbol(override or ticker)

    if override:
        if market == "GPW" and override.endswith(".PL"):
            base = override[:-3].rstrip(".")
            if base:
                return f"{base}.WA"
        return override

    if market == "GPW" and "." not in ticker:
        return f"{ticker}.WA"
    if market == "XETRA" and "." not in ticker:
        return f"{ticker}.DE"
    return ticker

def _default_transport(url: str, timeout: float) -> dict[str, Any]:
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 Inwestor/5.0",
            "Accept": "application/json,text/plain,*/*",
        },
    )
    with urlopen(request, timeout=timeout) as response:
        data = response.read()
    return json.loads(data.decode("utf-8"))


class YahooFinanceFinancialStatementProvider:
    """Yahoo Finance fundamentals-timeseries provider.

    Network access is isolated behind an injectable transport so tests never
    require Internet access.
    """

    name = "YAHOO_FINANCE"
    endpoint = (
        "https://query2.finance.yahoo.com/ws/fundamentals-timeseries/"
        "v1/finance/timeseries/{symbol}"
    )

    _METRICS: dict[str, str] = {
        "TotalRevenue": "revenue",
        "EBITDA": "ebitda",
        "EBIT": "ebit",
        "NetIncome": "net_income",
        "DilutedEPS": "eps",
        "OperatingCashFlow": "operating_cash_flow",
        "FreeCashFlow": "free_cash_flow",
        "TotalAssets": "total_assets",
        "TotalLiabilitiesNetMinorityInterest": "total_liabilities",
        "StockholdersEquity": "equity",
        "CurrentAssets": "current_assets",
        "CurrentLiabilities": "current_liabilities",
        "TotalDebt": "total_debt",
        "CashCashEquivalentsAndShortTermInvestments": "cash_and_cash_equivalents",
        "PretaxIncome": "pretax_income",
        "TaxProvision": "tax_expense",
        "AccountsReceivable": "accounts_receivable",
        "GrossProfit": "gross_profit",
        "NetPPE": "property_plant_equipment",
        "ReconciledDepreciation": "depreciation",
        "SellingGeneralAndAdministration": "sga_expense",
        "NetIncomeContinuousOperations": "income_from_continuing_operations",
        "RetainedEarnings": "retained_earnings",
        "DilutedAverageShares": "weighted_average_shares_diluted",
    }

    def __init__(
        self,
        *,
        transport: YahooTransport | None = None,
        timeout: float = 12.0,
        cache_ttl: float = 300.0,
        years: int = 8,
        clock: Callable[[], float] | None = None,
    ):
        self.transport = transport or _default_transport
        self.timeout = max(1.0, float(timeout))
        self.cache_ttl = max(0.0, float(cache_ttl))
        self.years = max(1, int(years))
        self.clock = clock or time.time
        self._cache: dict[str, tuple[float, list[dict[str, Any]]]] = {}

    def fetch(
        self,
        target: FinancialStatementTarget,
        *,
        known_periods: set[tuple[str, str]] | None = None,
    ) -> list[dict[str, Any]]:
        symbol = yahoo_symbol(target)
        now = self.clock()

        cached = self._cache.get(symbol)
        if cached is not None and now - cached[0] <= self.cache_ttl:
            return [dict(item) for item in cached[1]]

        reports: dict[tuple[str, str], dict[str, Any]] = {}
        for period_type, prefix in (("ANNUAL", "annual"), ("QUARTERLY", "quarterly")):
            data = self.transport(
                self._build_url(symbol, prefix=prefix, now=now),
                self.timeout,
            )
            self._merge_payload(
                reports,
                data,
                target=target,
                period_type=period_type,
                prefix=prefix,
            )

        rows = sorted(
            reports.values(),
            key=lambda item: (item["period_end"], item["period_type"]),
            reverse=True,
        )
        self._cache[symbol] = (now, [dict(item) for item in rows])
        return rows

    def _build_url(self, symbol: str, *, prefix: str, now: float) -> str:
        period2 = int(now) + 86400
        period1 = period2 - self.years * 366 * 86400
        metrics = ",".join(f"{prefix}{name}" for name in self._METRICS)
        query = urlencode(
            {
                "symbol": symbol,
                "type": metrics,
                "period1": period1,
                "period2": period2,
            }
        )
        return f"{self.endpoint.format(symbol=symbol)}?{query}"

    def _merge_payload(
        self,
        reports: dict[tuple[str, str], dict[str, Any]],
        payload: dict[str, Any],
        *,
        target: FinancialStatementTarget,
        period_type: str,
        prefix: str,
    ) -> None:
        timeseries = payload.get("timeseries") or {}
        error = timeseries.get("error")
        if error:
            if isinstance(error, dict):
                description = str(error.get("description") or error.get("code") or "")
            else:
                description = str(error)
            raise RuntimeError(description or "Yahoo Finance returned an error")

        for series in timeseries.get("result") or []:
            if not isinstance(series, dict):
                continue
            for yahoo_name, normalized_name in self._METRICS.items():
                series_name = f"{prefix}{yahoo_name}"
                entries = series.get(series_name)
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    if not isinstance(entry, dict):
                        continue
                    period_end = str(entry.get("asOfDate") or "").strip()
                    if not period_end and entry.get("timestamp") is not None:
                        period_end = datetime.fromtimestamp(
                            int(entry["timestamp"]), tz=timezone.utc
                        ).date().isoformat()
                    if not period_end:
                        continue

                    value = entry.get("reportedValue")
                    if isinstance(value, dict):
                        value = value.get("raw")
                    if value is None:
                        continue

                    row = reports.setdefault(
                        (period_end, period_type),
                        {
                            "period_end": period_end,
                            "period_type": period_type,
                            "fiscal_year": _safe_year(period_end),
                            "fiscal_quarter": _safe_quarter(entry, period_type),
                            "currency": str(
                                entry.get("currencyCode")
                                or target.currency
                                or ""
                            ).upper(),
                            "source": self.name,
                            "reported_at": period_end,
                        },
                    )
                    row[normalized_name] = float(value)


def _safe_year(period_end: str) -> int | None:
    try:
        return int(period_end[:4])
    except (TypeError, ValueError):
        return None


def _safe_quarter(entry: dict[str, Any], period_type: str) -> int | None:
    if period_type != "QUARTERLY":
        return None
    try:
        value = int(entry.get("fiscalQuarter"))
    except (TypeError, ValueError):
        return None
    return value if value in (1, 2, 3, 4) else None


_DEFAULT_PROVIDER = YahooFinanceFinancialStatementProvider()


def get_default_financial_statement_provider() -> FinancialStatementProvider:
    return _DEFAULT_PROVIDER
