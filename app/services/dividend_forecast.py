from __future__ import annotations
from datetime import date
from app.portfolio.positions import valued_positions

SOURCE = "BANKIER"
EVENT_TYPE = "DYWIDENDA — PRAWO"


def _num(value):
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def build_dividend_forecast(connection, *, user_id: int, positions=None, today=None):
    """Return the full future GPW dividend calendar enriched with private holdings.

    Every future BANKIER GPW dividend event is returned, even when the current
    user does not own the company.  For owned companies, one row is returned
    per account position with shares and expected gross.  No tax/net forecast
    is guessed here.
    """
    current = str(today or date.today().isoformat())
    source_positions = (
        list(positions)
        if positions is not None
        else list(valued_positions(connection, user_id=int(user_id)))
    )

    owned: dict[str, list[dict]] = {}
    for raw in source_positions:
        p = dict(raw)
        ticker = str(p.get("ticker") or "").strip().upper()
        market = str(p.get("market") or "").strip().upper()
        shares = _num(p.get("shares"))
        if ticker and market == "GPW" and shares is not None and shares > 0:
            owned.setdefault(ticker, []).append(p)

    fundamentals_available = (
        connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='fundamentals' LIMIT 1"
        ).fetchone()
        is not None
    )

    if fundamentals_available:
        rows = connection.execute(
            """
            SELECT ce.ticker, ce.company_name, ce.event_date, ce.payment_date,
                   ce.amount_per_share, ce.currency, ce.status, ce.source, ce.notes,
                   f.dividend_yield AS dividend_yield
            FROM calendar_events ce
            LEFT JOIN fundamentals f ON f.ticker = ce.ticker
            WHERE ce.source=?
              AND ce.event_type=?
              AND (ce.event_date>=? OR (ce.payment_date IS NOT NULL AND ce.payment_date>=?))
            ORDER BY ce.event_date, ce.payment_date, ce.ticker, ce.id
            """,
            (SOURCE, EVENT_TYPE, current, current),
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT ticker, company_name, event_date, payment_date,
                   amount_per_share, currency, status, source, notes,
                   NULL AS dividend_yield
            FROM calendar_events
            WHERE source=?
              AND event_type=?
              AND (event_date>=? OR (payment_date IS NOT NULL AND payment_date>=?))
            ORDER BY event_date, payment_date, ticker, id
            """,
            (SOURCE, EVENT_TYPE, current, current),
        ).fetchall()

    items = []
    seen = set()
    market_events = 0
    owned_forecasts = 0

    for raw in rows:
        event = dict(raw)
        ticker = str(event.get("ticker") or "").strip().upper()
        amount = _num(event.get("amount_per_share"))
        if not ticker or amount is None or amount < 0:
            continue

        key = (
            ticker,
            str(event.get("event_date") or ""),
            str(event.get("payment_date") or ""),
            amount,
            str(event.get("currency") or ""),
        )
        if key in seen:
            continue
        seen.add(key)
        market_events += 1

        common = {
            "ticker": ticker,
            "company_name": str(event.get("company_name") or ticker),
            "market": "GPW",
            "dividend_yield": _num(event.get("dividend_yield")),
            "last_buy_with_right": str(event.get("event_date") or ""),
            "payment_date": str(event.get("payment_date") or ""),
            "amount_per_share": amount,
            "currency": str(event.get("currency") or "PLN").upper(),
            "expected_tax": None,
            "expected_net": None,
            "status": str(event.get("status") or "PLANOWANE"),
            "source": SOURCE,
        }

        positions_for_ticker = owned.get(ticker, [])
        if positions_for_ticker:
            for p in positions_for_ticker:
                shares = float(_num(p.get("shares")) or 0.0)
                item = dict(common)
                item.update(
                    {
                        "company_name": str(p.get("name") or common["company_name"]),
                        "owned": True,
                        "account_number": str(p.get("account_number") or ""),
                        "account_type": str(p.get("account_type") or ""),
                        "shares": shares,
                        "expected_gross": round(shares * amount, 2),
                    }
                )
                items.append(item)
                owned_forecasts += 1
        else:
            item = dict(common)
            item.update(
                {
                    "owned": False,
                    "account_number": "",
                    "account_type": "",
                    "shares": None,
                    "expected_gross": None,
                }
            )
            items.append(item)

    items.sort(
        key=lambda x: (
            x["last_buy_with_right"] or x["payment_date"] or "9999",
            x["ticker"],
            0 if x["owned"] else 1,
            x["account_type"],
            x["account_number"],
        )
    )
    gross = round(
        sum(
            float(x["expected_gross"])
            for x in items
            if x["expected_gross"] is not None and x["currency"] == "PLN"
        ),
        2,
    )

    return {
        "scope": "all-gpw-with-current-user-portfolio-context",
        "source": SOURCE,
        "items": items,
        "count": len(items),
        "market_event_count": market_events,
        "owned_forecast_count": owned_forecasts,
        "expected_gross_pln": gross,
        "tax_forecast_available": False,
    }
