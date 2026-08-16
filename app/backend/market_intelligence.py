from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import sqlite3
from typing import Any, Protocol

from app.services.fundamentals import fetch_fundamentals, provider_symbol, save_fundamentals
from app.backend.financial_health_explainability import financial_health_explainability


class FundamentalProvider(Protocol):
    name: str
    def fetch(self, symbol: str) -> dict[str, Any]: ...


@dataclass(frozen=True)
class YahooFundamentalProvider:
    name: str = "Yahoo Finance / yfinance"
    def fetch(self, symbol: str) -> dict[str, Any]:
        return fetch_fundamentals(symbol)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _table(connection: sqlite3.Connection, name: str) -> bool:
    return connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def _completeness(row: dict[str, Any]) -> int:
    keys=("pe","pb","ev_ebitda","roe","net_margin","revenue_growth","earnings_growth","debt_to_equity","free_cash_flow","total_revenue","net_income")
    return round(sum(row.get(k) is not None for k in keys)*100/len(keys))


def list_universe(connection: sqlite3.Connection, *, enabled_only: bool=False) -> dict[str, Any]:
    if not _table(connection,"market_intelligence_universe"):
        return {"total":0,"enabled_count":0,"items":[]}
    where="WHERE enabled=1" if enabled_only else ""
    rows=connection.execute(f"SELECT * FROM market_intelligence_universe {where} ORDER BY favorite DESC,market,ticker").fetchall()
    items=[dict(r) for r in rows]
    return {"total":len(items),"enabled_count":sum(int(x.get("enabled") or 0) for x in items),"items":items}


def add_universe_item(connection: sqlite3.Connection, *, market: str, ticker: str, name: str="", currency: str="", provider_ticker: str="", source: str="MANUAL") -> dict[str,Any]:
    market=market.strip().upper(); ticker=ticker.strip().upper()
    if not market or not ticker: raise ValueError("Rynek i ticker są wymagane.")
    currency=(currency.strip().upper() or ("PLN" if market=="GPW" else "USD"))
    now=_now()
    connection.execute("""INSERT INTO market_intelligence_universe(market,ticker,name,currency,provider_ticker,enabled,favorite,source,created_at,updated_at)
      VALUES(?,?,?,?,?,1,0,?,?,?) ON CONFLICT(market,ticker) DO UPDATE SET name=CASE WHEN excluded.name<>'' THEN excluded.name ELSE name END,currency=CASE WHEN excluded.currency<>'' THEN excluded.currency ELSE currency END,provider_ticker=CASE WHEN excluded.provider_ticker<>'' THEN excluded.provider_ticker ELSE provider_ticker END,enabled=1,updated_at=excluded.updated_at""",(market,ticker,name.strip(),currency,provider_ticker.strip(),source,now,now))
    connection.commit()
    return dict(connection.execute("SELECT * FROM market_intelligence_universe WHERE market=? AND ticker=?",(market,ticker)).fetchone())


def update_universe_item(connection: sqlite3.Connection, item_id: int, **changes: Any) -> dict[str,Any]:
    row=connection.execute("SELECT * FROM market_intelligence_universe WHERE id=?",(item_id,)).fetchone()
    if row is None: raise LookupError("Nie znaleziono pozycji universum.")
    allowed={"name","currency","provider_ticker","enabled","favorite"}; values=[]; sets=[]
    for key,val in changes.items():
        if key in allowed and val is not None:
            if key in {"enabled","favorite"}: val=1 if bool(val) else 0
            elif key=="currency": val=str(val).strip().upper()
            else: val=str(val).strip()
            sets.append(f"{key}=?"); values.append(val)
    if sets:
        sets.append("updated_at=?"); values.append(_now()); values.append(item_id)
        connection.execute(f"UPDATE market_intelligence_universe SET {','.join(sets)} WHERE id=?",values); connection.commit()
    return dict(connection.execute("SELECT * FROM market_intelligence_universe WHERE id=?",(item_id,)).fetchone())


def delete_universe_item(connection: sqlite3.Connection, item_id: int) -> dict[str,Any]:
    row=connection.execute("SELECT market,ticker FROM market_intelligence_universe WHERE id=?",(item_id,)).fetchone()
    if row is None: raise LookupError("Nie znaleziono pozycji universum.")
    connection.execute("DELETE FROM market_intelligence_universe WHERE id=?",(item_id,)); connection.commit()
    return {"deleted":True,"id":item_id,"market":row[0],"ticker":row[1]}


def _source_rows(connection: sqlite3.Connection, source: str, group: str="") -> list[dict[str,Any]]:
    source=source.upper(); group=group.strip()
    if source=="PORTFOLIO":
        sql="SELECT DISTINCT market,ticker,name,currency,ticker_full provider_ticker FROM instruments"; params=()
    elif source=="WATCHLIST":
        sql="SELECT DISTINCT market,ticker,name,currency,'' provider_ticker FROM watchlist WHERE enabled=1"; params=()
    elif source=="SCANNER":
        sql="SELECT DISTINCT market,ticker,name,currency,provider_ticker FROM scanner_results"; params=()
    elif source=="GROUP":
        sql="SELECT DISTINCT market,ticker,name,currency,'' provider_ticker FROM watchlist WHERE enabled=1 AND UPPER(group_name)=UPPER(?)"; params=(group,)
    else: raise ValueError("Nieobsługiwane źródło importu.")
    try: return [dict(r) for r in connection.execute(sql,params).fetchall()]
    except sqlite3.OperationalError: return []


def import_universe(connection: sqlite3.Connection, *, source: str, group: str="", preview: bool=False) -> dict[str,Any]:
    rows=_source_rows(connection,source,group); existing={(r[0].upper(),r[1].upper()) for r in connection.execute("SELECT market,ticker FROM market_intelligence_universe").fetchall()}
    candidates=[]; new=[]; present=[]
    for row in rows:
        market=str(row.get("market") or "GPW").upper(); ticker=str(row.get("ticker") or "").upper()
        if not ticker: continue
        item={"market":market,"ticker":ticker,"name":str(row.get("name") or ""),"currency":str(row.get("currency") or ""),"provider_ticker":str(row.get("provider_ticker") or "")}
        candidates.append(item); (present if (market,ticker) in existing else new).append(item)
    if not preview:
        for item in candidates: add_universe_item(connection,**item,source=(f"GROUP:{group}" if source.upper()=="GROUP" else source.upper()))
    return {"source":source.upper(),"group":group,"total":len(candidates),"new_count":len(new),"existing_count":len(present),"imported_count":0 if preview else len(candidates),"items":new[:100]}


def available_groups(connection: sqlite3.Connection) -> list[str]:
    try: return [str(r[0]) for r in connection.execute("SELECT DISTINCT group_name FROM watchlist WHERE enabled=1 AND TRIM(group_name)<>'' ORDER BY group_name").fetchall()]
    except sqlite3.OperationalError: return []


def list_fundamentals(connection: sqlite3.Connection) -> dict[str, Any]:
    if _table(connection,"market_intelligence_universe"):
        rows=connection.execute("""SELECT u.*,f.* FROM market_intelligence_universe u LEFT JOIN fundamentals f ON UPPER(f.market)=UPPER(u.market) AND UPPER(f.ticker)=UPPER(u.ticker) WHERE u.enabled=1 ORDER BY u.favorite DESC,u.market,u.ticker""").fetchall()
    else:
        rows=connection.execute("SELECT * FROM fundamentals ORDER BY market,ticker").fetchall()
    items=[]
    for raw in rows:
        row=dict(raw); completeness=_completeness(row); market=str(row.get("market") or ""); ticker=str(row.get("ticker") or "")
        canonical_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='market_quotes'"
        ).fetchone()
        if canonical_exists:
            quote = connection.execute(
                """
                SELECT price
                FROM market_quotes
                WHERE UPPER(market)=UPPER(?)
                  AND UPPER(ticker)=UPPER(?)
                ORDER BY quote_time DESC
                LIMIT 1
                """,
                (market, ticker),
            ).fetchone()
        else:
            quote = None
        if quote is None:
            quote = connection.execute(
                "SELECT price FROM quotes WHERE UPPER(ticker)=UPPER(?) "
                "ORDER BY quote_time DESC LIMIT 1",
                (ticker,),
            ).fetchone()
        current=float(quote[0]) if quote and quote[0] is not None else None
        active=_canonical_active_fair_value(connection,market,ticker)
        proposal=None
        if _table(connection,"fair_value_proposals"):
            proposal=connection.execute("SELECT proposed_fair_value,confidence_score,status,id,created_at FROM fair_value_proposals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY id DESC LIMIT 1",(market,ticker)).fetchone()
        proposed=float(proposal[0]) if proposal and proposal[0] is not None else None; reference=proposed if proposed is not None else active
        potential=round((reference/current-1)*100,2) if current and reference is not None else None
        items.append({"universe_id":row.get("id"),"enabled":bool(row.get("enabled",1)),"favorite":bool(row.get("favorite",0)),"universe_source":str(row.get("source") or ""),"ticker":ticker,"name":str(row.get("name") or ""),"market":market,"currency":str(row.get("currency") or ""),"provider_ticker":str(row.get("provider_ticker") or ""),"updated_at":str(row.get("updated_at") or ""),"source":str(row.get("source") or ""),"fundamental_score":int(row.get("fundamental_score") or 0),"fundamental_rating":str(row.get("fundamental_rating") or ""),"completeness_pct":completeness,"status":"COMPLETE" if completeness>=80 else "PARTIAL" if completeness>=40 else "INSUFFICIENT","pe":row.get("pe"),"pb":row.get("pb"),"ev_ebitda":row.get("ev_ebitda"),"roe":row.get("roe"),"revenue_growth":row.get("revenue_growth"),"earnings_growth":row.get("earnings_growth"),"free_cash_flow":row.get("free_cash_flow"),"current_price":current,"active_fair_value":active,"proposed_fair_value":proposed,"fair_value_confidence":int(proposal[1]) if proposal else None,"fair_value_status":str(proposal[2]) if proposal else "NONE","fair_value_proposal_id":int(proposal[3]) if proposal else None,"fair_value_created_at":str(proposal[4]) if proposal else "","potential_pct":potential})
    return {"total":len(items),"items":items}


def intelligence_status(connection: sqlite3.Connection) -> dict[str, Any]:
    items=list_fundamentals(connection)["items"]; cached=sum(1 for x in items if x.get("updated_at")); complete=sum(1 for x in items if x["status"]=="COMPLETE"); latest=max((str(x.get("updated_at") or "") for x in items),default="")
    return {"provider":"Yahoo Finance / yfinance","target_count":len(items),"cached_count":cached,"complete_count":complete,"pending_count":max(0,len(items)-cached),"last_update":latest}


def _target(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str,str] | None:
    if _table(connection,"market_intelligence_universe"):
        row=connection.execute("SELECT ticker,name,market,currency,provider_ticker FROM market_intelligence_universe WHERE enabled=1 AND UPPER(market)=? AND UPPER(ticker)=? LIMIT 1",(market.upper(),ticker.upper())).fetchone()
        if row: return dict(row)
    row=connection.execute("SELECT ticker,name,market,currency,ticker_full provider_ticker FROM instruments WHERE UPPER(market)=? AND UPPER(ticker)=? LIMIT 1",(market.upper(),ticker.upper())).fetchone()
    return dict(row) if row else None


def refresh_one(connection: sqlite3.Connection, *, market: str, ticker: str, provider: FundamentalProvider | None=None) -> dict[str,Any]:
    target=_target(connection,market,ticker)
    if target is None: raise ValueError(f"Nie znaleziono instrumentu {market}:{ticker}.")
    # Compatibility: an explicit refresh of an instrument also enrolls it in the
    # Market Intelligence universe.  Without this, databases upgraded to RC1.6.0f
    # have an empty universe table and the freshly cached fundamentals disappear
    # from list_fundamentals() and intelligence_status().
    if _table(connection,"market_intelligence_universe"):
        exists=connection.execute(
            "SELECT 1 FROM market_intelligence_universe WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) LIMIT 1",
            (target["market"],target["ticker"]),
        ).fetchone()
        if exists is None:
            add_universe_item(
                connection,
                market=target["market"],
                ticker=target["ticker"],
                name=str(target.get("name") or ""),
                currency=str(target.get("currency") or ""),
                provider_ticker=str(target.get("provider_ticker") or ""),
                source="REFRESH",
            )
    selected=provider or YahooFundamentalProvider(); symbol=provider_symbol(target["ticker"],target["market"],str(target.get("provider_ticker") or "")); data=selected.fetch(symbol)
    save_fundamentals(connection,target["ticker"],target["name"],target["market"],target.get("currency","") or "",symbol,data)
    item=next((x for x in list_fundamentals(connection)["items"] if x["ticker"].upper()==ticker.upper() and x["market"].upper()==market.upper()),None)
    return {"updated":1,"failed_count":0,"failed":[],"total":1,"item":item,"finished_at":_now()}


def refresh_all(connection: sqlite3.Connection, provider: FundamentalProvider | None=None) -> dict[str,Any]:
    selected=provider or YahooFundamentalProvider(); targets=list_universe(connection,enabled_only=True)["items"] if _table(connection,"market_intelligence_universe") else []
    if not targets: targets=[dict(r) for r in connection.execute("SELECT ticker,name,market,currency,ticker_full provider_ticker FROM instruments ORDER BY market,ticker").fetchall()]
    updated=0; failed=[]
    for target in targets:
        symbol=provider_symbol(target["ticker"],target["market"],str(target.get("provider_ticker") or ""))
        try: save_fundamentals(connection,target["ticker"],target.get("name","") or "",target["market"],target.get("currency","") or "",symbol,selected.fetch(symbol)); updated+=1
        except Exception as exc: failed.append(f"{target['market']}:{target['ticker']}: {exc}")
    return {"updated":updated,"failed_count":len(failed),"failed":failed,"total":len(targets),"finished_at":_now()}

def financial_health_snapshot(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("Rynek i ticker są wymagane.")

    result = financial_health_explainability(
        connection,
        market=market,
        ticker=ticker,
    )
    return {
        "market": result["market"],
        "ticker": result["ticker"],
        "score": result.get("score"),
        "rating": result.get("rating") or "INCOMPLETE",
        "confidence_pct": float(result.get("confidence_pct") or 0.0),
        "complete": bool(result.get("complete")),
        "highest_severity": result.get("highest_severity") or "INFO",
        "risk_flag_count": int(result.get("risk_flag_count") or 0),
        "risk_flags": list(result.get("risk_flags") or []),
        "drivers": list(result.get("drivers") or []),
        "positive_drivers": list(result.get("positive_drivers") or []),
        "negative_drivers": list(result.get("negative_drivers") or []),
        "strongest_driver": result.get("strongest_driver"),
        "weakest_driver": result.get("weakest_driver"),
        "summary": str(result.get("summary") or ""),
    }

def _canonical_active_fair_value(connection, market, ticker):
    """Return last approved Fair Value, falling back to Watchlist value."""
    approved = None
    if _table(connection, "fair_value_proposals"):
        approved = connection.execute(
            """
            SELECT proposed_fair_value
            FROM fair_value_proposals
            WHERE UPPER(market)=UPPER(?)
              AND UPPER(ticker)=UPPER(?)
              AND UPPER(status)='APPROVED'
            ORDER BY id DESC
            LIMIT 1
            """,
            (market, ticker),
        ).fetchone()
    if approved and approved[0] is not None:
        return float(approved[0])

    watch = connection.execute(
        """
        SELECT fair_value
        FROM watchlist
        WHERE UPPER(market)=UPPER(?)
          AND UPPER(ticker)=UPPER(?)
        LIMIT 1
        """,
        (market, ticker),
    ).fetchone()
    return float(watch[0]) if watch and watch[0] is not None else None

