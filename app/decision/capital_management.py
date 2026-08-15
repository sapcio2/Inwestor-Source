from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
import json
import math
import sqlite3
from typing import Any

from app.core.services.account_type import AccountType
from app.decision.analytics_engine import analyze_portfolio
from app.decision.helpers import safe_float


@dataclass
class PositionSizingResult:
    ticker: str
    name: str
    account_type: str
    current_price: float
    current_value_pln: float
    current_weight_pct: float
    target_weight_pct: float
    max_weight_pct: float
    risk_per_share: float
    stop_price: float
    score: int
    confidence: int
    kelly_fraction_pct: float
    safe_kelly_pct: float
    risk_based_amount_pln: float
    weight_based_capacity_pln: float
    recommended_amount_pln: float
    recommended_shares: int
    projected_weight_pct: float
    tranche_count: int
    tranche_amount_pln: float
    action: str
    reasons: list[str]
    warnings: list[str]


DEFAULTS = {
    "portfolio_risk_pct": 1.0,
    "max_position_pct": 12.0,
    "min_cash_reserve_pct": 10.0,
    "safe_kelly_multiplier": 0.25,
    "default_stop_pct": 12.0,
    "max_single_tranche_pct": 35.0,
    "ike_max_share_pct": 45.0,
}


def _setting(
    connection: sqlite3.Connection,
    key: str,
    default: float,
) -> float:
    try:
        row = connection.execute(
            "SELECT value FROM capital_settings WHERE key=?",
            (key,),
        ).fetchone()
        return float(row["value"]) if row else default
    except (sqlite3.OperationalError, ValueError, TypeError):
        return default


def settings(connection: sqlite3.Connection) -> dict[str, float]:
    return {
        key: _setting(connection, key, value)
        for key, value in DEFAULTS.items()
    }


def save_settings(connection: sqlite3.Connection, values: dict[str, float]) -> None:
    for key, value in values.items():
        connection.execute(
            """
            INSERT INTO capital_settings(key,value)
            VALUES(?,?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """,
            (key, str(value)),
        )
    connection.commit()


def cash_reserve_pct(connection: sqlite3.Connection) -> float:
    """Return the configured minimum cash reserve percentage."""
    value = _setting(
        connection,
        "min_cash_reserve_pct",
        DEFAULTS["min_cash_reserve_pct"],
    )
    return max(0.0, min(float(value), 90.0))


def save_cash_reserve_pct(
    connection: sqlite3.Connection,
    value: float,
) -> float:
    """Persist the cash reserve used by PurchaseService and capital planning."""
    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Rezerwa gotówki musi być liczbą.") from exc

    if not 0.0 <= normalized <= 90.0:
        raise ValueError("Rezerwa gotówki musi mieścić się w zakresie 0–90%.")

    save_settings(
        connection,
        {"min_cash_reserve_pct": normalized},
    )
    return normalized


def _latest_decision_stats(connection: sqlite3.Connection, ticker: str) -> dict[str, float]:
    try:
        rows = connection.execute(
            """
            SELECT d.action,d.engine_score,d.confidence,
                   q.price AS current_price,
                   CASE
                     WHEN COALESCE(d.execution_price,0)>0 THEN d.execution_price
                     ELSE d.planned_price
                   END AS entry_price
            FROM investor_decisions d
            LEFT JOIN quotes q ON q.ticker=d.ticker
            WHERE d.ticker=?
              AND d.status IN ('WYKONANA','ZAMKNIĘTA')
              AND d.action IN ('KUP','SPRZEDAJ','REDUKUJ')
            ORDER BY d.created_at DESC
            LIMIT 50
            """,
            (ticker,),
        ).fetchall()
    except sqlite3.OperationalError:
        return {
            "win_rate": 0.5,
            "avg_win": 0.10,
            "avg_loss": 0.08,
            "count": 0,
        }

    wins = []
    losses = []
    for row in rows:
        entry = safe_float(row["entry_price"])
        current = safe_float(row["current_price"])
        if entry <= 0 or current <= 0:
            continue
        if row["action"] in {"SPRZEDAJ", "REDUKUJ"}:
            result = entry / current - 1
        else:
            result = current / entry - 1
        if result > 0:
            wins.append(result)
        elif result < 0:
            losses.append(abs(result))

    total = len(wins) + len(losses)
    return {
        "win_rate": len(wins) / total if total else 0.5,
        "avg_win": sum(wins) / len(wins) if wins else 0.10,
        "avg_loss": sum(losses) / len(losses) if losses else 0.08,
        "count": total,
    }



def _ensure_user_capital_settings(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS user_capital_settings (
            user_id INTEGER NOT NULL,
            key TEXT NOT NULL,
            value REAL NOT NULL,
            PRIMARY KEY(user_id, key)
        )
        """
    )


def _legacy_admin_user_id(connection: sqlite3.Connection) -> int | None:
    try:
        row = connection.execute(
            """
            SELECT id
            FROM auth_users
            WHERE UPPER(role)='ADMIN'
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()
    except sqlite3.Error:
        return None
    if not row:
        return None
    try:
        return int(row["id"])
    except (TypeError, KeyError):
        return int(row[0])


def user_cash_reserve_pct(
    connection: sqlite3.Connection,
    user_id: int,
) -> float:
    _ensure_user_capital_settings(connection)
    row = connection.execute(
        """
        SELECT value
        FROM user_capital_settings
        WHERE user_id=? AND key='min_cash_reserve_pct'
        """,
        (int(user_id),),
    ).fetchone()
    if row:
        try:
            return float(row["value"])
        except (TypeError, KeyError):
            return float(row[0])

    if _legacy_admin_user_id(connection) == int(user_id):
        return cash_reserve_pct(connection)

    return float(DEFAULTS["min_cash_reserve_pct"])


def save_user_cash_reserve_pct(
    connection: sqlite3.Connection,
    user_id: int,
    value: float,
) -> float:
    normalized = float(value)
    if not 0 <= normalized < 100:
        raise ValueError("min_cash_reserve_pct musi być w zakresie 0 <= x < 100")

    _ensure_user_capital_settings(connection)
    connection.execute(
        """
        INSERT INTO user_capital_settings(user_id,key,value)
        VALUES(?, 'min_cash_reserve_pct', ?)
        ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value
        """,
        (int(user_id), normalized),
    )
    connection.commit()
    return normalized

def kelly_fraction(win_rate: float, avg_win: float, avg_loss: float) -> float:
    if avg_win <= 0 or avg_loss <= 0:
        return 0.0
    payoff = avg_win / avg_loss
    value = win_rate - (1 - win_rate) / payoff
    return max(0.0, min(1.0, value))


def _watch_levels(connection: sqlite3.Connection, ticker: str) -> dict[str, float]:
    try:
        row = connection.execute(
            """
            SELECT buy1,buy2,buy3,stop_loss,take_profit,target_weight
            FROM watchlist
            WHERE ticker=?
            """,
            (ticker,),
        ).fetchone()
    except sqlite3.OperationalError:
        row = None

    if row is None:
        return {
            "buy1": 0.0,
            "buy2": 0.0,
            "buy3": 0.0,
            "stop_loss": 0.0,
            "take_profit": 0.0,
            "target_weight": 0.0,
        }
    return {key: safe_float(row[key]) for key in (
        "buy1", "buy2", "buy3", "stop_loss", "take_profit", "target_weight"
    )}


def _account_totals(analysis: dict[str, Any]) -> dict[str, float]:
    totals: dict[str, float] = {}
    for row in analysis["positions"]:
        account = row["account_type"] or "NIEZNANY"
        totals[account] = totals.get(account, 0.0) + safe_float(row["value_pln"])
    return totals


def calculate_position_size(
    connection: sqlite3.Connection,
    row: dict[str, Any],
    total_portfolio_value: float,
    available_cash: float,
    account_totals: dict[str, float],
    capital_config: dict[str, float],
) -> PositionSizingResult:
    ticker = row["ticker"]
    price = safe_float(row["current_price"])
    currency = str(row.get("currency") or "PLN").upper()
    
    fx_row = connection.execute(
        "SELECT rate FROM fx_rates WHERE pair=?",
        (f"{currency}PLN",),
    ).fetchone()

    fx = 1.0 if currency == "PLN" else (
        safe_float(fx_row["rate"]) if fx_row else 0.0
    )

    unit_price_pln = price * fx if fx > 0 else 0.0

    current_value = safe_float(row["value_pln"])
    current_weight = safe_float(row["weight_pct"])
    account_type = row["account_type"] or ""
    watch = _watch_levels(connection, ticker)

    max_weight = capital_config["max_position_pct"]
    target_weight = watch["target_weight"] if watch["target_weight"] > 0 else min(
        max_weight,
        max(4.0, current_weight if current_weight > 0 else 6.0),
    )

    stop_price = watch["stop_loss"]
    if stop_price <= 0 and price > 0:
        stop_price = price * (1 - capital_config["default_stop_pct"] / 100)

    risk_per_share = max(0.0, price - stop_price)
    portfolio_risk_amount = total_portfolio_value * (
        capital_config["portfolio_risk_pct"] / 100
    )

    if risk_per_share > 0:
        risk_shares = math.floor(portfolio_risk_amount / risk_per_share)
        risk_based_amount = risk_shares * price
    else:
        risk_based_amount = 0.0

    max_position_value = total_portfolio_value * max_weight / 100
    target_position_value = total_portfolio_value * target_weight / 100
    weight_capacity = max(
        0.0,
        min(max_position_value, target_position_value) - current_value,
    )

    stats = _latest_decision_stats(connection, ticker)
    raw_kelly = kelly_fraction(
        stats["win_rate"],
        stats["avg_win"],
        stats["avg_loss"],
    )
    safe_kelly = raw_kelly * capital_config["safe_kelly_multiplier"]
    kelly_amount = total_portfolio_value * safe_kelly

    reserve_amount = available_cash * (
        capital_config["min_cash_reserve_pct"] / 100
    )
    deployable_cash = max(0.0, available_cash - reserve_amount)

    recommended_amount = min(
        value for value in (
            risk_based_amount if risk_based_amount > 0 else float("inf"),
            weight_capacity if weight_capacity > 0 else float("inf"),
            kelly_amount if kelly_amount > 0 else float("inf"),
            deployable_cash,
        )
    )
    if math.isinf(recommended_amount):
        recommended_amount = min(weight_capacity, deployable_cash)

    warnings: list[str] = []
    reasons: list[str] = []

    if price <= 0:
        recommended_amount = 0
        warnings.append("brak aktualnego kursu")
    if row["confidence"] < 60:
        recommended_amount *= 0.5
        warnings.append("niska pewność danych — zmniejszono wielkość o 50%")
    if row["risk"]["score"] < 50:
        recommended_amount *= 0.5
        warnings.append("podwyższone ryzyko pozycji")
    if current_weight >= max_weight:
        recommended_amount = 0
        warnings.append("pozycja osiągnęła maksymalną wagę")
    if row["decision"] not in {
        "DOKUPUJ ZGODNIE Z PLANEM",
        "TRZYMAJ",
        "OBSERWUJ",
    }:
        recommended_amount = 0
        warnings.append("silnik nie dopuszcza obecnie zwiększania pozycji")

    if account_type.upper() == AccountType.IKE:
        ike_value = account_totals.get(account_type, 0.0)
        ike_limit_value = total_portfolio_value * (
            capital_config["ike_max_share_pct"] / 100
        )
        if ike_value >= ike_limit_value:
            recommended_amount = 0
            warnings.append("udział IKE osiągnął ustawiony limit portfela")

    if weight_capacity > 0:
        reasons.append(f"pojemność do wagi docelowej: {weight_capacity:,.0f} zł")
    if risk_based_amount > 0:
        reasons.append(f"limit wynikający ze stop-loss: {risk_based_amount:,.0f} zł")
    if stats["count"] >= 5:
        reasons.append(
            f"bezpieczny Kelly: {safe_kelly * 100:.2f}% portfela"
        )
    else:
        reasons.append("Kelly oparty na krótkiej historii — traktuj ostrożnie")

    recommended_amount = max(0.0, recommended_amount)
    shares = (
        math.floor(recommended_amount / unit_price_pln)
        if unit_price_pln > 0
        else 0
    )
    recommended_amount = shares * unit_price_pln

    tranche_cap = deployable_cash * (
        capital_config["max_single_tranche_pct"] / 100
    )
    tranche_count = (
        max(1, math.ceil(recommended_amount / tranche_cap))
        if recommended_amount > 0 and tranche_cap > 0
        else 0
    )
    tranche_amount = recommended_amount / tranche_count if tranche_count else 0.0

    projected_value = current_value + recommended_amount
    projected_weight = (
        projected_value / (total_portfolio_value + recommended_amount) * 100
        if total_portfolio_value + recommended_amount > 0 else 0.0
    )

    if recommended_amount <= 0:
        action = "NIE ZWIĘKSZAJ"
    elif row["watch_signal"] in {"KUP 1", "KUP 2", "KUP 3"}:
        action = "KUP W TRANSZACH"
    elif row["watch_signal"] == "BLISKO ZAKUPU":
        action = "USTAW LIMIT"
    else:
        action = "CZEKAJ NA STREFĘ"

    return PositionSizingResult(
        ticker=ticker,
        name=row["name"],
        account_type=account_type,
        current_price=price,
        current_value_pln=current_value,
        current_weight_pct=current_weight,
        target_weight_pct=target_weight,
        max_weight_pct=max_weight,
        risk_per_share=risk_per_share,
        stop_price=stop_price,
        score=int(row["total_score"]),
        confidence=int(row["confidence"]),
        kelly_fraction_pct=raw_kelly * 100,
        safe_kelly_pct=safe_kelly * 100,
        risk_based_amount_pln=risk_based_amount,
        weight_based_capacity_pln=weight_capacity,
        recommended_amount_pln=recommended_amount,
        recommended_shares=shares,
        projected_weight_pct=projected_weight,
        tranche_count=tranche_count,
        tranche_amount_pln=tranche_amount,
        action=action,
        reasons=reasons,
        warnings=warnings,
    )


def capital_plan(
    connection: sqlite3.Connection,
    available_cash: float,
) -> dict[str, Any]:
    config = settings(connection)
    analysis = analyze_portfolio(connection)
    total_value = safe_float(analysis["total_value"])
    account_totals = _account_totals(analysis)

    results = [
        calculate_position_size(
            connection,
            row,
            total_value,
            available_cash,
            account_totals,
            config,
        )
        for row in analysis["positions"]
    ]

    results.sort(
        key=lambda item: (
            item.recommended_amount_pln,
            item.score,
        ),
        reverse=True,
    )

    reserve = available_cash * config["min_cash_reserve_pct"] / 100
    deployable = max(0.0, available_cash - reserve)
    planned = sum(item.recommended_amount_pln for item in results)

    if planned > deployable and planned > 0:
        scale = deployable / planned
        for item in results:
            if item.recommended_amount_pln <= 0:
                continue
            scaled = item.recommended_amount_pln * scale
            item.recommended_shares = (
                math.floor(scaled / item.current_price)
                if item.current_price > 0 else 0
            )
            item.recommended_amount_pln = (
                item.recommended_shares * item.current_price
            )
            item.tranche_count = max(
                1,
                item.tranche_count,
            ) if item.recommended_amount_pln > 0 else 0
            item.tranche_amount_pln = (
                item.recommended_amount_pln / item.tranche_count
                if item.tranche_count else 0.0
            )

    planned = sum(item.recommended_amount_pln for item in results)
    remaining = max(0.0, available_cash - reserve - planned)

    rebalance = []
    for item in results:
        gap = item.target_weight_pct - item.current_weight_pct
        if gap > 2:
            status = "NIEDOWAŻONA"
        elif gap < -2:
            status = "PRZEWAŻONA"
        else:
            status = "W NORMIE"
        rebalance.append(
            {
                "ticker": item.ticker,
                "name": item.name,
                "account_type": item.account_type,
                "current_weight_pct": item.current_weight_pct,
                "target_weight_pct": item.target_weight_pct,
                "gap_pct": gap,
                "status": status,
                "suggested_amount_pln": item.recommended_amount_pln,
            }
        )

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "available_cash": available_cash,
        "reserve": reserve,
        "deployable": deployable,
        "planned": planned,
        "remaining": remaining,
        "portfolio_value": total_value,
        "settings": config,
        "account_totals": account_totals,
        "positions": [asdict(item) for item in results],
        "rebalance": rebalance,
    }


def save_capital_plan(connection: sqlite3.Connection, plan: dict[str, Any]) -> int:
    cursor = connection.execute(
        """
        INSERT INTO capital_plan_snapshots(
            created_at,available_cash,reserve_pln,planned_pln,
            remaining_pln,portfolio_value_pln,plan_json
        ) VALUES(?,?,?,?,?,?,?)
        """,
        (
            plan["created_at"],
            plan["available_cash"],
            plan["reserve"],
            plan["planned"],
            plan["remaining"],
            plan["portfolio_value"],
            json.dumps(plan, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def capital_plan_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT id,created_at,available_cash,reserve_pln,
               planned_pln,remaining_pln,portfolio_value_pln
        FROM capital_plan_snapshots
        ORDER BY created_at DESC,id DESC
        LIMIT 100
        """
    ).fetchall()
