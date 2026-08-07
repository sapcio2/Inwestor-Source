from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import sqlite3
from typing import Any

from app.backend.dcf_valuation import dcf_valuation
from app.backend.comparable_valuation import comparable_valuation


def _ensure_tables(connection: sqlite3.Connection) -> None:
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS fair_value_proposals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        market TEXT NOT NULL,
        ticker TEXT NOT NULL,
        currency TEXT NOT NULL DEFAULT '',
        current_price REAL,
        proposed_fair_value REAL NOT NULL,
        confidence_score INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDING',
        models_json TEXT NOT NULL DEFAULT '[]',
        warnings_json TEXT NOT NULL DEFAULT '[]',
        fundamentals_updated_at TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        reviewed_at TEXT NOT NULL DEFAULT '',
        review_note TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_fv_proposals_market_ticker
        ON fair_value_proposals(market,ticker,created_at DESC);
    CREATE TABLE IF NOT EXISTS fair_value_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proposal_id INTEGER NOT NULL,
        market TEXT NOT NULL,
        ticker TEXT NOT NULL,
        action TEXT NOT NULL,
        fair_value REAL NOT NULL,
        created_at TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT ''
    );
    """)
    connection.commit()


def _number(value: Any) -> float | None:
    try:
        number=float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _latest_price(connection: sqlite3.Connection, ticker: str) -> float | None:
    row=connection.execute("SELECT price FROM quotes WHERE UPPER(ticker)=UPPER(?) LIMIT 1",(ticker,)).fetchone()
    return _number(row[0]) if row else None


def _fundamental(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any]:
    row=connection.execute("SELECT * FROM fundamentals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY updated_at DESC LIMIT 1",(market,ticker)).fetchone()
    if row is None:
        raise ValueError(f"Brak danych fundamentalnych dla {market}:{ticker}.")
    return dict(row)


def _models(row: dict[str, Any], price: float) -> tuple[list[dict[str, Any]], list[str]]:
    models=[]; warnings=[]
    pe=_number(row.get('pe')); pb=_number(row.get('pb')); ev=_number(row.get('ev_ebitda'))
    growth=_number(row.get('earnings_growth')); roe=_number(row.get('roe')); fcf=_number(row.get('free_cash_flow')); cap=_number(row.get('market_cap'))
    if pe and pe>0:
        target=max(8.0,min(22.0,12.0 + max(-2.0,min(6.0,(growth or 0)/5.0))))
        models.append({'model':'EARNINGS_MULTIPLE','label':'Mnożnik zysków','fair_value':round(price*target/pe,2),'weight':35,'details':f'P/E {pe:.2f} → docelowe {target:.2f}'})
    if pb and pb>0:
        target=max(0.8,min(3.5,1.0 + max(0.0,(roe or 0))/15.0))
        models.append({'model':'BOOK_VALUE','label':'Wartość księgowa','fair_value':round(price*target/pb,2),'weight':20,'details':f'P/BV {pb:.2f} → docelowe {target:.2f}'})
    if ev and ev>0:
        target=max(5.0,min(14.0,8.0 + max(-1.0,min(4.0,(growth or 0)/8.0))))
        models.append({'model':'EV_EBITDA','label':'EV/EBITDA','fair_value':round(price*target/ev,2),'weight':25,'details':f'EV/EBITDA {ev:.2f} → docelowe {target:.2f}'})
    if fcf and cap and cap>0 and fcf>0:
        yield_now=fcf/cap
        target_yield=0.055
        models.append({'model':'FCF_YIELD','label':'Rentowność FCF','fair_value':round(price*yield_now/target_yield,2),'weight':20,'details':f'FCF yield {yield_now*100:.1f}% → docelowe 5,5%'})
    if not models:
        warnings.append('Za mało danych do wiarygodnej wyceny.')
    return models,warnings


def create_proposal(connection: sqlite3.Connection, *, market: str, ticker: str) -> dict[str, Any]:
    _ensure_tables(connection)
    row=_fundamental(connection,market,ticker)
    price=_latest_price(connection,ticker)
    if not price or price<=0:
        raise ValueError(f"Brak aktualnego kursu dla {market}:{ticker}.")
    models,warnings=_models(row,price)
    try:
        dcf=dcf_valuation(connection,market=market,ticker=ticker)
        dcf_value=_number(dcf.get('intrinsic_value_per_share'))
        if dcf_value and dcf_value>0:
            assumptions=dcf.get('assumptions') or {}
            models.append({
                'model':'DCF',
                'label':'DCF',
                'fair_value':round(dcf_value,2),
                'weight':35,
                'details':(
                    f"FCF {dcf.get('base_free_cash_flow',0):.2f}; "
                    f"wzrost {assumptions.get('forecast_growth_pct',0):.2f}%; "
                    f"WACC {assumptions.get('wacc_pct',0):.2f}%; "
                    f"terminal {assumptions.get('terminal_growth_pct',0):.2f}%"
                ),
            })
            warnings.extend(dcf.get('warnings') or [])
        else:
            warnings.append('DCF: brak wartości na akcję — sprawdź liczbę akcji lub market cap.')
    except (ValueError, sqlite3.OperationalError) as exc:
        # DCF jest modelem opcjonalnym. Historyczne/minimalne schematy
        # używane przez Fair Value mogą nie mieć jeszcze financial_statements.
        # W takim przypadku zachowujemy pełną kompatybilność legacy i po prostu
        # pomijamy DCF zamiast przerywać tworzenie propozycji.
        warnings.append(f'DCF: pominięto ({exc})')
    try:
        comparable=comparable_valuation(connection,market=market,ticker=ticker)
        comparable_value=_number(comparable.get('base_value'))
        if comparable_value and comparable_value>0:
            models.append({
                'model':'COMPARABLES',
                'label':'Comparable Valuation',
                'fair_value':round(comparable_value,2),
                'weight':30,
                'details':(
                    f"Bear {comparable.get('bear_value',0):.2f}; "
                    f"Base {comparable_value:.2f}; "
                    f"Bull {comparable.get('bull_value',0):.2f}; "
                    f"confidence {comparable.get('confidence_score',0)}%"
                ),
            })
            warnings.extend(comparable.get('warnings') or [])
        else:
            warnings.append('Comparables: brak wiarygodnej wartości bazowej.')
    except (ValueError, sqlite3.OperationalError) as exc:
        warnings.append(f'Comparables: pominięto ({exc})')
    valid=[m for m in models if m['fair_value']>0]
    if not valid:
        raise ValueError('Nie można wyliczyć Fair Value z dostępnych danych.')
    weight=sum(m['weight'] for m in valid)
    fv=sum(m['fair_value']*m['weight'] for m in valid)/weight
    spread=(max(m['fair_value'] for m in valid)-min(m['fair_value'] for m in valid))/fv if len(valid)>1 else .35
    confidence=max(20,min(95,35+len(valid)*15-int(spread*30)))
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    cur=connection.execute("""INSERT INTO fair_value_proposals(market,ticker,currency,current_price,proposed_fair_value,confidence_score,status,models_json,warnings_json,fundamentals_updated_at,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (market.upper(),ticker.upper(),str(row.get('currency') or ''),price,round(fv,2),confidence,'PENDING',json.dumps(valid,ensure_ascii=False),json.dumps(warnings,ensure_ascii=False),str(row.get('updated_at') or ''),now))
    pid=int(cur.lastrowid); connection.execute("INSERT INTO fair_value_history(proposal_id,market,ticker,action,fair_value,created_at,note) VALUES(?,?,?,?,?,?,?)",(pid,market.upper(),ticker.upper(),'PROPOSED',round(fv,2),now,'')); connection.commit()
    return get_proposal(connection,pid)


def _decode(row: dict[str,Any]) -> dict[str,Any]:
    row['models']=json.loads(row.pop('models_json') or '[]'); row['warnings']=json.loads(row.pop('warnings_json') or '[]')
    return row


def get_proposal(connection: sqlite3.Connection, proposal_id: int) -> dict[str,Any]:
    _ensure_tables(connection)
    row=connection.execute('SELECT * FROM fair_value_proposals WHERE id=?',(proposal_id,)).fetchone()
    if row is None: raise ValueError('Nie znaleziono propozycji Fair Value.')
    return _decode(dict(row))


def list_proposals(connection: sqlite3.Connection, status: str='') -> dict[str,Any]:
    _ensure_tables(connection)
    sql='SELECT * FROM fair_value_proposals'; params=[]
    if status: sql+=' WHERE status=?'; params.append(status.upper())
    sql+=' ORDER BY created_at DESC,id DESC'
    items=[_decode(dict(r)) for r in connection.execute(sql,params).fetchall()]
    return {'total':len(items),'items':items}


def review_proposal(connection: sqlite3.Connection, proposal_id: int, *, action: str, note: str='') -> dict[str,Any]:
    proposal=get_proposal(connection,proposal_id)
    if proposal['status']!='PENDING': raise ValueError('Propozycja została już zweryfikowana.')
    action=action.upper()
    if action not in {'APPROVE','REJECT'}: raise ValueError('Nieprawidłowa decyzja weryfikacyjna.')
    status='APPROVED' if action=='APPROVE' else 'REJECTED'; now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    connection.execute('UPDATE fair_value_proposals SET status=?,reviewed_at=?,review_note=? WHERE id=?',(status,now,note,proposal_id))
    if status=='APPROVED':
        connection.execute("UPDATE watchlist SET fair_value=?, fair_value_source='VALUATION_ENGINE' WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)",(proposal['proposed_fair_value'],proposal['market'],proposal['ticker']))
    connection.execute('INSERT INTO fair_value_history(proposal_id,market,ticker,action,fair_value,created_at,note) VALUES(?,?,?,?,?,?,?)',(proposal_id,proposal['market'],proposal['ticker'],status,proposal['proposed_fair_value'],now,note))
    connection.commit(); return get_proposal(connection,proposal_id)


def history(connection: sqlite3.Connection, market: str='', ticker: str='') -> dict[str,Any]:
    _ensure_tables(connection); sql='SELECT * FROM fair_value_history WHERE 1=1'; params=[]
    if market: sql+=' AND UPPER(market)=UPPER(?)'; params.append(market)
    if ticker: sql+=' AND UPPER(ticker)=UPPER(?)'; params.append(ticker)
    sql+=' ORDER BY created_at DESC,id DESC'
    items=[dict(r) for r in connection.execute(sql,params).fetchall()]
    return {'total':len(items),'items':items}


def proposal_state(connection: sqlite3.Connection) -> dict[tuple[str, str], dict[str, Any]]:
    _ensure_tables(connection)
    rows=connection.execute(
        """SELECT p.* FROM fair_value_proposals p
        JOIN (SELECT market,ticker,MAX(id) id FROM fair_value_proposals GROUP BY market,ticker) latest
          ON latest.id=p.id"""
    ).fetchall()
    return {(str(r["market"]).upper(),str(r["ticker"]).upper()):_decode(dict(r)) for r in rows}


def create_batch(connection: sqlite3.Connection, *, mode: str = "MISSING") -> dict[str, Any]:
    mode=str(mode or "MISSING").upper()
    if mode not in {"ALL","MISSING"}:
        raise ValueError("Nieprawidłowy tryb wyliczania Fair Value.")
    _ensure_tables(connection)
    latest=proposal_state(connection)
    rows=connection.execute(
        """SELECT market,ticker FROM fundamentals
        WHERE COALESCE(ticker,'')<>''
        GROUP BY UPPER(market),UPPER(ticker)
        ORDER BY UPPER(market),UPPER(ticker)"""
    ).fetchall()
    created=[]; skipped=[]; failed=[]
    for row in rows:
        market=str(row["market"] or "").upper(); ticker=str(row["ticker"] or "").upper()
        previous=latest.get((market,ticker))
        if mode=="MISSING" and previous is not None:
            skipped.append({"market":market,"ticker":ticker,"reason":"Propozycja już istnieje."})
            continue
        try:
            created.append(create_proposal(connection,market=market,ticker=ticker))
        except ValueError as exc:
            failed.append({"market":market,"ticker":ticker,"reason":str(exc)})
    return {
        "mode":mode,"total":len(rows),"created_count":len(created),
        "skipped_count":len(skipped),"failed_count":len(failed),
        "created":created,"skipped":skipped,"failed":failed,
        "finished_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
