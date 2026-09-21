from __future__ import annotations
from datetime import date, datetime, timezone
import hashlib
import sqlite3
from typing import Any
from app.services.dividend_forecast import build_dividend_forecast
DEFAULT_NOTICE_DAYS = 7
EVENT_TYPE = "RIGHTS_UPCOMING"
def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _num(value):
    try: return None if value is None else float(value)
    except (TypeError, ValueError): return None
def _event_key(*, user_id, ticker, event_date, account_number, event_type):
    raw = "|".join((str(int(user_id)), str(ticker).strip().upper(), str(event_date), str(account_number), str(event_type)))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
def reconcile_dividend_notification_events(connection: sqlite3.Connection, *, user_id: int, today=None, notice_days: int = DEFAULT_NOTICE_DAYS, positions=None) -> dict[str, Any]:
    current_day = today if isinstance(today, date) else date.fromisoformat(str(today or date.today().isoformat())[:10])
    selected_notice_days = max(0, min(int(notice_days), 90))
    forecast = build_dividend_forecast(connection, user_id=int(user_id), positions=positions, today=current_day.isoformat())
    observed = created = 0
    created_at = _now()
    for raw in forecast.get("items") or []:
        if not isinstance(raw, dict) or not bool(raw.get("owned")): continue
        ticker = str(raw.get("ticker") or "").strip().upper(); event_date = str(raw.get("last_buy_with_right") or "")[:10]
        account_number = str(raw.get("account_number") or ""); account_type = str(raw.get("account_type") or "")
        if not ticker or not event_date: continue
        try: event_day = date.fromisoformat(event_date)
        except ValueError: continue
        days_until = (event_day-current_day).days
        if days_until < 0 or days_until > selected_notice_days: continue
        observed += 1
        key = _event_key(user_id=user_id,ticker=ticker,event_date=event_date,account_number=account_number,event_type=EVENT_TYPE)
        existed = connection.execute(
            "SELECT 1 FROM dividend_notification_events WHERE event_key=? LIMIT 1",
            (key,),
        ).fetchone() is not None
        connection.execute(
            """INSERT INTO dividend_notification_events(
                   event_key,user_id,event_type,ticker,company_name,event_date,payment_date,
                   amount_per_share,dividend_yield,currency,account_type,shares,
                   expected_gross,days_until,created_at
               ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(event_key) DO UPDATE SET
                   company_name=excluded.company_name,
                   payment_date=excluded.payment_date,
                   amount_per_share=excluded.amount_per_share,
                   dividend_yield=excluded.dividend_yield,
                   currency=excluded.currency,
                   account_type=excluded.account_type,
                   shares=excluded.shares,
                   expected_gross=excluded.expected_gross,
                   days_until=excluded.days_until""",
            (
                key,int(user_id),EVENT_TYPE,ticker,str(raw.get("company_name") or ticker),
                event_date,str(raw.get("payment_date") or ""),_num(raw.get("amount_per_share")),
                _num(raw.get("dividend_yield")),str(raw.get("currency") or "PLN").upper(),
                account_type,_num(raw.get("shares")),_num(raw.get("expected_gross")),
                int(days_until),created_at,
            ),
        )
        if not existed: created += 1
    connection.commit()
    return {"observed":observed,"events_created":created,"notice_days":selected_notice_days}
def list_dividend_notification_events_after_id(connection: sqlite3.Connection, *, user_id: int, after_id: int=0, limit: int=100) -> list[dict[str, Any]]:
    rows=connection.execute("""SELECT id,event_key,user_id,event_type,ticker,company_name,event_date,payment_date,amount_per_share,dividend_yield,currency,account_type,shares,expected_gross,days_until,created_at FROM dividend_notification_events WHERE user_id=? AND id>? ORDER BY id ASC LIMIT ?""",(int(user_id),max(0,int(after_id)),max(1,min(int(limit),500)))).fetchall()
    return [dict(row) for row in rows]
