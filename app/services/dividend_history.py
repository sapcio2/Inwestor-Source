from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Any


def _num(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None



def _deduplicate_gpw_sources(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Prefer BANKIER for the same GPW dividend event; keep YFINANCE as fallback.

    BANKIER stores last-buy-with-right while YFINANCE stores ex-date, so dates can
    differ by several calendar days around weekends.  A YFINANCE row is suppressed
    only when a BANKIER row for the same ticker/currency/amount is within 7 days.
    Database rows are intentionally left untouched.
    """
    bankier: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for item in items:
        if item.get("source") == "BANKIER":
            bankier[(item["ticker"], item["currency"])].append(item)

    def parsed(value: str):
        try:
            return date.fromisoformat(value)
        except (TypeError, ValueError):
            return None

    visible: list[dict[str, Any]] = []
    for item in items:
        if item.get("source") != "YFINANCE":
            visible.append(item)
            continue
        item_date = parsed(item.get("ex_date", ""))
        amount = _num(item.get("amount_per_share"))
        duplicate = False
        if item_date is not None and amount is not None:
            for candidate in bankier.get((item["ticker"], item["currency"]), []):
                candidate_date = parsed(candidate.get("ex_date", ""))
                candidate_amount = _num(candidate.get("amount_per_share"))
                if candidate_date is None or candidate_amount is None:
                    continue
                if abs(candidate_amount - amount) <= 0.000001 and abs((candidate_date - item_date).days) <= 7:
                    duplicate = True
                    break
        if not duplicate:
            visible.append(item)
    return visible

def build_dividend_market_history(connection, *, limit: int = 5000) -> dict[str, Any]:
    """Read source-labelled market dividend history without mixing it with broker cash flows.

    The table is global market/reference data.  Actual user cash receipts remain in the
    authenticated transactions dividend endpoint and are deliberately not joined here.
    """
    safe_limit = max(1, min(int(limit or 5000), 5000))
    rows = connection.execute(
        """
        SELECT ticker, company_name, ex_date, payment_date,
               amount_per_share, currency, source, updated_at
        FROM dividend_history_external
        ORDER BY ex_date DESC, ticker, source
        LIMIT ?
        """,
        (safe_limit,),
    ).fetchall()

    items: list[dict[str, Any]] = []
    by_ticker: dict[str, list[dict[str, Any]]] = defaultdict(list)
    sources: set[str] = set()
    currencies: set[str] = set()

    for raw in rows:
        row = dict(raw)
        ticker = str(row.get("ticker") or "").strip().upper()
        ex_date = str(row.get("ex_date") or "").strip()
        amount = _num(row.get("amount_per_share"))
        if not ticker or not ex_date or amount is None or amount < 0:
            continue
        item = {
            "ticker": ticker,
            "company_name": str(row.get("company_name") or ticker),
            "ex_date": ex_date,
            "payment_date": str(row.get("payment_date") or ""),
            "amount_per_share": amount,
            "currency": str(row.get("currency") or "").upper(),
            "source": str(row.get("source") or ""),
            "updated_at": str(row.get("updated_at") or ""),
        }
        items.append(item)
        by_ticker[ticker].append(item)
        if item["source"]:
            sources.add(item["source"])
        if item["currency"]:
            currencies.add(item["currency"])

    items = _deduplicate_gpw_sources(items)
    by_ticker = defaultdict(list)
    sources = set()
    currencies = set()
    for item in items:
        by_ticker[item["ticker"]].append(item)
        if item["source"]:
            sources.add(item["source"])
        if item["currency"]:
            currencies.add(item["currency"])

    companies = []
    for ticker, history in by_ticker.items():
        history.sort(key=lambda x: (x["ex_date"], 1 if x["source"] == "BANKIER" else 0, x["source"]), reverse=True)
        latest = history[0]
        companies.append({
            "ticker": ticker,
            "company_name": latest["company_name"],
            "history_count": len(history),
            "latest_ex_date": latest["ex_date"],
            "latest_payment_date": latest["payment_date"],
            "latest_amount_per_share": latest["amount_per_share"],
            "currency": latest["currency"],
            "source": latest["source"],
            "first_ex_date": min(x["ex_date"] for x in history),
        })
    companies.sort(key=lambda x: (x["latest_ex_date"], x["ticker"]), reverse=True)

    return {
        "scope": "market-reference-history",
        "items": items,
        "companies": companies,
        "count": len(items),
        "company_count": len(companies),
        "sources": sorted(sources),
        "currencies": sorted(currencies),
        "actual_payments_source": "/api/v1/transactions/dividends",
        "semantics": {
            "ex_date": "legacy storage field; YFINANCE=provider ex-dividend date, BANKIER=last trading day with right to acquire dividend",
            "BANKIER": "last_buy_with_right; never inferred or presented as ex-date",
            "source_deduplication": "for the same GPW ticker/currency/amount within 7 calendar days prefer BANKIER over YFINANCE; stored source rows remain unchanged",
            "actual_payments": "kept separate; broker XTB cash operations",
        },
    }
