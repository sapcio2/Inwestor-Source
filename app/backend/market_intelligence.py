from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from typing import Any, Protocol

from app.services.fundamentals import fetch_fundamentals, provider_symbol, save_fundamentals


class FundamentalProvider(Protocol):
    name: str
    def fetch(self, symbol: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class YahooFundamentalProvider:
    name: str = "Yahoo Finance / yfinance"
    def fetch(self, symbol: str) -> dict[str, Any]:
        return fetch_fundamentals(symbol)


def _completeness(row: dict[str, Any]) -> int:
    keys = ("pe", "pb", "ev_ebitda", "roe", "net_margin", "revenue_growth", "earnings_growth", "debt_to_equity", "free_cash_flow", "total_revenue", "net_income")
    present = sum(row.get(key) is not None for key in keys)
    return round(present * 100 / len(keys))


def list_fundamentals(connection: sqlite3.Connection) -> dict[str, Any]:
    rows = connection.execute("SELECT * FROM fundamentals ORDER BY market,ticker").fetchall()
    items=[]
    for raw in rows:
        row=dict(raw); completeness=_completeness(row)
        items.append({
            "ticker": str(row.get("ticker") or ""), "name": str(row.get("name") or ""),
            "market": str(row.get("market") or ""), "currency": str(row.get("currency") or ""),
            "provider_ticker": str(row.get("provider_ticker") or ""), "updated_at": str(row.get("updated_at") or ""),
            "source": str(row.get("source") or ""), "fundamental_score": int(row.get("fundamental_score") or 0),
            "fundamental_rating": str(row.get("fundamental_rating") or ""), "completeness_pct": completeness,
            "status": "COMPLETE" if completeness >= 80 else "PARTIAL" if completeness >= 40 else "INSUFFICIENT",
            "pe": row.get("pe"), "pb": row.get("pb"), "ev_ebitda": row.get("ev_ebitda"),
            "roe": row.get("roe"), "revenue_growth": row.get("revenue_growth"),
            "earnings_growth": row.get("earnings_growth"), "free_cash_flow": row.get("free_cash_flow"),
        })
    return {"total": len(items), "items": items}


def intelligence_status(connection: sqlite3.Connection) -> dict[str, Any]:
    cached = int(connection.execute("SELECT COUNT(*) FROM fundamentals").fetchone()[0])
    targets = int(connection.execute("SELECT COUNT(DISTINCT ticker) FROM instruments").fetchone()[0])
    latest = connection.execute("SELECT COALESCE(MAX(updated_at),'') FROM fundamentals").fetchone()[0]
    complete = sum(1 for item in list_fundamentals(connection)["items"] if item["status"] == "COMPLETE")
    return {"provider": "Yahoo Finance / yfinance", "target_count": targets, "cached_count": cached,
            "complete_count": complete, "pending_count": max(0, targets-cached), "last_update": str(latest or "")}


def _target(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str,str] | None:
    row=connection.execute("SELECT ticker,name,market,currency,ticker_full FROM instruments WHERE UPPER(market)=? AND UPPER(ticker)=? LIMIT 1",(market.upper(),ticker.upper())).fetchone()
    if row is None:
        row=connection.execute("SELECT ticker,name,market,currency,provider_ticker FROM scanner_results WHERE UPPER(market)=? AND UPPER(ticker)=? LIMIT 1",(market.upper(),ticker.upper())).fetchone()
    return dict(row) if row else None


def refresh_one(connection: sqlite3.Connection, *, market: str, ticker: str, provider: FundamentalProvider | None=None) -> dict[str,Any]:
    target=_target(connection,market,ticker)
    if target is None: raise ValueError(f"Nie znaleziono instrumentu {market}:{ticker}.")
    selected=provider or YahooFundamentalProvider()
    symbol=provider_symbol(target["ticker"], target["market"], str(target.get("provider_ticker") or ""))
    data=selected.fetch(symbol)
    save_fundamentals(connection,target["ticker"],target["name"],target["market"],target.get("currency","") or "",symbol,data)
    item=next((x for x in list_fundamentals(connection)["items"] if x["ticker"].upper()==ticker.upper() and x["market"].upper()==market.upper()),None)
    return {"updated": 1, "failed": [], "item": item, "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def refresh_all(connection: sqlite3.Connection, provider: FundamentalProvider | None=None) -> dict[str,Any]:
    selected=provider or YahooFundamentalProvider(); rows=connection.execute("SELECT ticker,name,market,currency,ticker_full FROM instruments ORDER BY market,ticker").fetchall()
    updated=0; failed=[]
    for raw in rows:
        target=dict(raw); symbol=provider_symbol(target["ticker"],target["market"],"")
        try:
            data=selected.fetch(symbol); save_fundamentals(connection,target["ticker"],target["name"],target["market"],target.get("currency","") or "",symbol,data); updated+=1
        except Exception as exc: failed.append(f"{target['market']}:{target['ticker']}: {exc}")
    return {"updated": updated, "failed_count": len(failed), "failed": failed, "total": len(rows), "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
