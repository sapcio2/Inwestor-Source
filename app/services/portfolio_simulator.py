from __future__ import annotations

from datetime import datetime
import json
import sqlite3
from typing import Any

from app.core.services.order_side import OrderSide
from app.portfolio.positions import valued_positions


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _fx_rates(connection: sqlite3.Connection) -> dict[str, float]:
    rates = {"PLN": 1.0, "USD": 0.0, "EUR": 0.0}
    for row in connection.execute("SELECT pair,rate FROM fx_rates").fetchall():
        if row["pair"] == "USDPLN":
            rates["USD"] = _float(row["rate"])
        elif row["pair"] == "EURPLN":
            rates["EUR"] = _float(row["rate"])
    return rates


def available_instruments(connection: sqlite3.Connection) -> list[dict[str, str]]:
    items: dict[str, dict[str, str]] = {}
    for table in ("instruments", "watchlist", "scanner_results"):
        try:
            rows = connection.execute(
                f"SELECT ticker,name,market,currency FROM {table}"
            ).fetchall()
        except sqlite3.OperationalError:
            continue
        for row in rows:
            items.setdefault(
                row["ticker"],
                {
                    "ticker": row["ticker"],
                    "name": row["name"],
                    "market": row["market"],
                    "currency": row["currency"],
                },
            )
    return sorted(items.values(), key=lambda row: (row["name"], row["ticker"]))


def current_portfolio(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in valued_positions(connection, user_id=user_id):
        ticker = row["ticker"]
        item = result.setdefault(
            ticker,
            {
                "ticker": ticker,
                "name": row["name"],
                "market": row["market"],
                "currency": row["currency"],
                "shares": 0.0,
                "cost_native": 0.0,
                "value_pln": 0.0,
                "gain_pln": 0.0,
                "price": _float(row["current_price"]),
                "fx": _float(row["fx"]),
            },
        )
        shares = _float(row["shares"])
        item["shares"] += shares
        item["cost_native"] += shares * _float(row["avg_price"])
        item["value_pln"] += _float(row["value_pln"])
        item["gain_pln"] += _float(row["unrealized_pln"])

    for item in result.values():
        item["avg_price"] = (
            item["cost_native"] / item["shares"] if item["shares"] > 0 else 0.0
        )
    return result


def simulate(
    connection: sqlite3.Connection,
    actions: list[dict[str, Any]],
    starting_cash_pln: float,
    max_position_pct: float,
    user_id: int | None = None,
) -> dict[str, Any]:
    portfolio = current_portfolio(connection, user_id=user_id)
    initial_portfolio = {
        ticker: dict(item)
        for ticker, item in portfolio.items()
    }
    rates = _fx_rates(connection)

    quotes = {
        row["ticker"]: _float(row["price"])
        for row in connection.execute("SELECT ticker,price FROM quotes").fetchall()
    }
    instruments = {
        row["ticker"]: row
        for row in available_instruments(connection)
    }

    initial_value = sum(item["value_pln"] for item in portfolio.values())
    initial_total = initial_value + float(starting_cash_pln)
    initial_values = sorted(
        (
            (ticker, float(item.get("value_pln") or 0.0))
            for ticker, item in initial_portfolio.items()
            if float(item.get("shares") or 0.0) > 1e-9
        ),
        key=lambda pair: pair[1],
        reverse=True,
    )
    initial_top3_value = sum(value for _, value in initial_values[:3])
    initial_top5_value = sum(value for _, value in initial_values[:5])
    initial_largest_ticker = initial_values[0][0] if initial_values else ""
    initial_largest_value = initial_values[0][1] if initial_values else 0.0
    initial_position_count = len(initial_values)

    cash = float(starting_cash_pln)
    realized_pln = 0.0
    warnings: list[str] = []
    action_results: list[dict[str, Any]] = []

    for index, raw in enumerate(actions, start=1):
        ticker = str(raw.get("ticker", "")).upper()
        side = str(raw.get("side", OrderSide.BUY)).upper()
        quantity = max(0.0, _float(raw.get("quantity")))
        custom_price = _float(raw.get("price"))
        instrument = instruments.get(ticker)

        if instrument is None:
            warnings.append(f"{ticker}: brak instrumentu.")
            continue
        if quantity <= 0:
            warnings.append(f"{ticker}: liczba akcji musi być dodatnia.")
            continue

        currency = instrument["currency"]
        fx = rates.get(currency, 0.0)
        if currency == "PLN":
            fx = 1.0
        if fx <= 0:
            warnings.append(f"{ticker}: brak kursu {currency}/PLN.")
            continue

        price = custom_price if custom_price > 0 else quotes.get(ticker, 0.0)
        if price <= 0:
            warnings.append(f"{ticker}: brak ceny.")
            continue

        item = portfolio.setdefault(
            ticker,
            {
                "ticker": ticker,
                "name": instrument["name"],
                "market": instrument["market"],
                "currency": currency,
                "shares": 0.0,
                "cost_native": 0.0,
                "value_pln": 0.0,
                "gain_pln": 0.0,
                "price": price,
                "fx": fx,
                "avg_price": 0.0,
            },
        )
        item["price"] = price
        item["fx"] = fx
        amount_pln = quantity * price * fx

        before_shares = item["shares"]
        before_avg = item["avg_price"]

        if side == OrderSide.BUY:
            if amount_pln > cash:
                warnings.append(
                    f"{ticker}: zakup kosztuje {amount_pln:,.2f} zł, "
                    f"a dostępna gotówka to {cash:,.2f} zł."
                )
            cash -= amount_pln
            item["cost_native"] += quantity * price
            item["shares"] += quantity
            item["avg_price"] = item["cost_native"] / item["shares"]
            realized_action = 0.0
        elif side == OrderSide.SELL:
            sold = min(quantity, item["shares"])
            if sold < quantity:
                warnings.append(
                    f"{ticker}: próba sprzedaży {quantity:.2f}, "
                    f"posiadane {item['shares']:.2f}; przyjęto {sold:.2f}."
                )
            quantity = sold
            amount_pln = quantity * price * fx
            average = item["avg_price"]
            realized_action = quantity * (price - average) * fx
            realized_pln += realized_action
            cash += amount_pln
            item["shares"] -= quantity
            item["cost_native"] = max(
                0.0, item["cost_native"] - quantity * average
            )
            item["avg_price"] = (
                item["cost_native"] / item["shares"]
                if item["shares"] > 0 else 0.0
            )
        else:
            warnings.append(f"{ticker}: nieznany typ operacji {side}.")
            continue

        action_results.append(
            {
                "index": index,
                "ticker": ticker,
                "name": item["name"],
                "side": side,
                "quantity": quantity,
                "price": price,
                "currency": currency,
                "amount_pln": amount_pln,
                "before_shares": before_shares,
                "after_shares": item["shares"],
                "before_avg": before_avg,
                "after_avg": item["avg_price"],
                "realized_pln": realized_action,
            }
        )

    rows: list[dict[str, Any]] = []
    total_positions = 0.0
    for item in portfolio.values():
        if item["shares"] <= 1e-9:
            continue
        value_pln = item["shares"] * item["price"] * item["fx"]
        cost_pln = item["cost_native"] * item["fx"]
        gain_pln = value_pln - cost_pln
        total_positions += value_pln
        rows.append(
            {
                **item,
                "value_pln": value_pln,
                "gain_pln": gain_pln,
                "return_pct": (
                    (value_pln / cost_pln - 1) * 100 if cost_pln > 0 else 0.0
                ),
            }
        )

    projected_total = total_positions + cash
    for row in rows:
        row["weight_pct"] = (
            row["value_pln"] / projected_total * 100
            if projected_total > 0 else 0.0
        )
        if row["weight_pct"] > max_position_pct:
            warnings.append(
                f"{row['ticker']}: waga {row['weight_pct']:.2f}% "
                f"przekracza limit {max_position_pct:.2f}%."
            )

    rows.sort(key=lambda row: row["value_pln"], reverse=True)
    top3 = sum(row["value_pln"] for row in rows[:3])
    top5 = sum(row["value_pln"] for row in rows[:5])
    largest_after = rows[0] if rows else None

    before_top3_pct = (
        initial_top3_value / initial_total * 100
        if initial_total > 0 else 0.0
    )
    before_top5_pct = (
        initial_top5_value / initial_total * 100
        if initial_total > 0 else 0.0
    )
    before_largest_pct = (
        initial_largest_value / initial_total * 100
        if initial_total > 0 else 0.0
    )
    after_top3_pct = top3 / projected_total * 100 if projected_total > 0 else 0.0
    after_top5_pct = top5 / projected_total * 100 if projected_total > 0 else 0.0
    after_largest_pct = (
        float(largest_after["weight_pct"])
        if largest_after is not None else 0.0
    )

    after_by_ticker = {str(row["ticker"]): row for row in rows}
    changes = []
    all_tickers = sorted(set(initial_portfolio) | set(after_by_ticker))
    for ticker in all_tickers:
        before = initial_portfolio.get(ticker) or {}
        after = after_by_ticker.get(ticker) or {}

        before_shares = float(before.get("shares") or 0.0)
        after_shares = float(after.get("shares") or 0.0)
        before_value = float(before.get("value_pln") or 0.0)
        after_value = float(after.get("value_pln") or 0.0)
        before_weight = (
            before_value / initial_total * 100
            if initial_total > 0 else 0.0
        )
        after_weight = float(after.get("weight_pct") or 0.0)

        if (
            abs(after_shares - before_shares) <= 1e-9
            and abs(after_value - before_value) <= 0.005
        ):
            continue

        changes.append(
            {
                "ticker": ticker,
                "name": str(
                    after.get("name")
                    or before.get("name")
                    or ticker
                ),
                "before_shares": before_shares,
                "after_shares": after_shares,
                "shares_delta": after_shares - before_shares,
                "before_value_pln": before_value,
                "after_value_pln": after_value,
                "value_delta_pln": after_value - before_value,
                "before_weight_pct": before_weight,
                "after_weight_pct": after_weight,
                "weight_delta_pp": after_weight - before_weight,
            }
        )

    comparison = {
        "before": {
            "positions_value_pln": initial_value,
            "cash_pln": float(starting_cash_pln),
            "total_pln": initial_total,
            "top3_pct": before_top3_pct,
            "top5_pct": before_top5_pct,
            "largest_position_ticker": initial_largest_ticker,
            "largest_position_pct": before_largest_pct,
            "position_count": initial_position_count,
        },
        "after": {
            "positions_value_pln": total_positions,
            "cash_pln": cash,
            "total_pln": projected_total,
            "top3_pct": after_top3_pct,
            "top5_pct": after_top5_pct,
            "largest_position_ticker": (
                str(largest_after["ticker"])
                if largest_after is not None else ""
            ),
            "largest_position_pct": after_largest_pct,
            "position_count": len(rows),
        },
        "delta": {
            "positions_value_pln": total_positions - initial_value,
            "cash_pln": cash - float(starting_cash_pln),
            "total_pln": projected_total - initial_total,
            "top3_pp": after_top3_pct - before_top3_pct,
            "top5_pp": after_top5_pct - before_top5_pct,
            "largest_position_pp": after_largest_pct - before_largest_pct,
            "position_count": len(rows) - initial_position_count,
        },
    }

    stress = []
    for change_pct in (-10, -5, 5, 10):
        stressed_positions = total_positions * (1 + change_pct / 100)
        stressed_total = stressed_positions + cash
        stress.append(
            {
                "change_pct": change_pct,
                "portfolio_value": stressed_total,
                "difference": stressed_total - projected_total,
            }
        )

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "starting_cash_pln": starting_cash_pln,
        "cash_after_pln": cash,
        "initial_positions_value_pln": initial_value,
        "projected_positions_value_pln": total_positions,
        "projected_total_pln": projected_total,
        "realized_pln": realized_pln,
        "top3_pct": after_top3_pct,
        "top5_pct": after_top5_pct,
        "max_position_pct": max_position_pct,
        "comparison": comparison,
        "changes": changes,
        "actions": action_results,
        "positions": rows,
        "warnings": list(dict.fromkeys(warnings)),
        "stress": stress,
    }


def save_scenario(
    connection: sqlite3.Connection,
    name: str,
    result: dict[str, Any],
    user_id: int | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO portfolio_simulations(
            created_at,name,starting_cash_pln,cash_after_pln,
            projected_total_pln,realized_pln,top3_pct,top5_pct,
            scenario_json
        ) VALUES(?,?,?,?,?,?,?,?,?)
        """,
        (
            result["created_at"],
            name,
            result["starting_cash_pln"],
            result["cash_after_pln"],
            result["projected_total_pln"],
            result["realized_pln"],
            result["top3_pct"],
            result["top5_pct"],
            json.dumps(result, ensure_ascii=False),
        ),
    )
    simulation_id = int(cursor.lastrowid)
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='portfolio_simulation_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                "INSERT OR REPLACE INTO portfolio_simulation_owners("
                "portfolio_simulation_id,user_id) VALUES(?,?)",
                (simulation_id, int(user_id)),
            )
    connection.commit()
    return simulation_id


def simulation_history(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    limit: int = 200,
) -> list[sqlite3.Row]:
    safe_limit = max(1, min(500, int(limit or 200)))
    if user_id is None:
        return connection.execute(
            "SELECT id,created_at,name,starting_cash_pln,cash_after_pln,"
            "projected_total_pln,realized_pln,top3_pct,top5_pct,scenario_json "
            "FROM portfolio_simulations "
            "ORDER BY created_at DESC,id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()
    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='portfolio_simulation_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return []
    return connection.execute(
        "SELECT s.id,s.created_at,s.name,s.starting_cash_pln,s.cash_after_pln,"
        "s.projected_total_pln,s.realized_pln,s.top3_pct,s.top5_pct,s.scenario_json "
        "FROM portfolio_simulations s JOIN portfolio_simulation_owners o "
        "ON o.portfolio_simulation_id=s.id AND o.user_id=? "
        "ORDER BY s.created_at DESC,s.id DESC LIMIT ?",
        (int(user_id), safe_limit),
    ).fetchall()


def simulation_by_id(
    connection: sqlite3.Connection,
    simulation_id: int,
    *,
    user_id: int | None = None,
):
    if user_id is None:
        return connection.execute(
            "SELECT id,created_at,name,starting_cash_pln,cash_after_pln,"
            "projected_total_pln,realized_pln,top3_pct,top5_pct,scenario_json "
            "FROM portfolio_simulations WHERE id=?",
            (int(simulation_id),),
        ).fetchone()
    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='portfolio_simulation_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return None
    return connection.execute(
        "SELECT s.id,s.created_at,s.name,s.starting_cash_pln,s.cash_after_pln,"
        "s.projected_total_pln,s.realized_pln,s.top3_pct,s.top5_pct,s.scenario_json "
        "FROM portfolio_simulations s JOIN portfolio_simulation_owners o "
        "ON o.portfolio_simulation_id=s.id AND o.user_id=? WHERE s.id=?",
        (int(user_id), int(simulation_id)),
    ).fetchone()
