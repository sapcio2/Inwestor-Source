from __future__ import annotations

from datetime import date, datetime
import json
import math
import sqlite3
from typing import Any

from app.decision.analytics_engine import analyze_portfolio
from app.decision.helpers import safe_float


VALID_STATUSES = ("PLANOWANA", "WYKONANA", "ANULOWANA", "ZAMKNIĘTA")
VALID_ACTIONS = ("KUP", "SPRZEDAJ", "TRZYMAJ", "OBSERWUJ", "REDUKUJ")


def build_action_plan(connection: sqlite3.Connection) -> dict[str, Any]:
    analysis = analyze_portfolio(connection)
    sections = {
        "DOKUPUJ": [],
        "TRZYMAJ": [],
        "OBSERWUJ": [],
        "NIE ZWIĘKSZAJ": [],
        "WERYFIKUJ": [],
    }

    for row in analysis["positions"]:
        decision = row["decision"]
        if decision == "DOKUPUJ ZGODNIE Z PLANEM":
            section = "DOKUPUJ"
        elif decision == "TRZYMAJ":
            section = "TRZYMAJ"
        elif decision == "OBSERWUJ":
            section = "OBSERWUJ"
        elif decision in {
            "NIE ZWIĘKSZAJ",
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ",
        }:
            section = "NIE ZWIĘKSZAJ"
        else:
            section = "WERYFIKUJ"

        conditions = []
        if row["watch_signal"] in {"KUP 1", "KUP 2", "KUP 3"}:
            conditions.append(f"strefa {row['watch_signal']}")
        if row["weight_pct"] >= 12:
            conditions.append(f"waga {row['weight_pct']:.1f}% — kontroluj koncentrację")
        if row["confidence"] < 65:
            conditions.append("uzupełnij dane przed decyzją")
        if row["warnings"]:
            conditions.extend(row["warnings"][:2])
        if not conditions:
            conditions.append("utrzymuj plan i obserwuj zmianę oceny")

        item = dict(row)
        item["section"] = section
        item["conditions"] = conditions
        sections[section].append(item)

    return {
        "created_at": analysis["created_at"],
        "portfolio_score": analysis["portfolio_score"],
        "confidence": analysis["confidence"],
        "total_value": analysis["total_value"],
        "total_gain": analysis["total_gain"],
        "sections": sections,
        "positions": analysis["positions"],
        "warnings": analysis["warnings"],
    }


def create_decision(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    company_name: str,
    action: str,
    status: str,
    planned_shares: float,
    planned_price: float,
    target_price: float,
    stop_price: float,
    engine_score: int,
    confidence: int,
    reason: str,
    note: str,
) -> int:
    if action not in VALID_ACTIONS:
        raise ValueError("Nieprawidłowy rodzaj decyzji.")
    if status not in VALID_STATUSES:
        raise ValueError("Nieprawidłowy status decyzji.")

    now = datetime.now().isoformat(timespec="seconds")
    cursor = connection.execute(
        """
        INSERT INTO investor_decisions(
            created_at,updated_at,ticker,company_name,action,status,
            planned_shares,planned_price,target_price,stop_price,
            engine_score,confidence,reason,note
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            now, now, ticker, company_name, action, status,
            planned_shares, planned_price, target_price, stop_price,
            engine_score, confidence, reason, note,
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def update_decision_status(
    connection: sqlite3.Connection,
    decision_id: int,
    status: str,
    execution_price: float = 0.0,
    execution_shares: float = 0.0,
    closing_note: str = "",
) -> None:
    if status not in VALID_STATUSES:
        raise ValueError("Nieprawidłowy status decyzji.")

    connection.execute(
        """
        UPDATE investor_decisions
        SET status=?,execution_price=?,execution_shares=?,
            closing_note=?,updated_at=?
        WHERE id=?
        """,
        (
            status,
            execution_price,
            execution_shares,
            closing_note,
            datetime.now().isoformat(timespec="seconds"),
            decision_id,
        ),
    )
    connection.commit()


def decision_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT d.*,
               q.price AS current_price,
               q.quote_time
        FROM investor_decisions d
        LEFT JOIN quotes q ON q.ticker=d.ticker
        ORDER BY d.created_at DESC,d.id DESC
        LIMIT 500
        """
    ).fetchall()


def decision_performance(row) -> dict[str, Any]:
    planned_price = safe_float(row["planned_price"])
    execution_price = safe_float(row["execution_price"])
    current_price = safe_float(row["current_price"])
    base_price = execution_price if execution_price > 0 else planned_price

    return_pct = 0.0
    if base_price > 0 and current_price > 0:
        if row["action"] in {"SPRZEDAJ", "REDUKUJ"}:
            return_pct = (base_price / current_price - 1) * 100
        else:
            return_pct = (current_price / base_price - 1) * 100

    try:
        created = datetime.fromisoformat(row["created_at"]).date()
        age_days = (date.today() - created).days
    except Exception:
        age_days = 0

    horizon = "0–6 dni"
    if age_days >= 90:
        horizon = "90+ dni"
    elif age_days >= 30:
        horizon = "30–89 dni"
    elif age_days >= 7:
        horizon = "7–29 dni"

    return {
        "return_pct": return_pct,
        "age_days": age_days,
        "horizon": horizon,
    }


def build_cash_plan(
    connection: sqlite3.Connection,
    available_cash: float,
    reserve_pct: float,
    max_position_pct: float,
    max_tranche_pct: float = 25.0,
) -> dict[str, Any]:
    if available_cash < 0:
        raise ValueError("Dostępna gotówka nie może być ujemna.")
    if not 0 <= reserve_pct < 100:
        raise ValueError("Rezerwa musi mieścić się w zakresie 0–99%.")
    if max_position_pct <= 0:
        raise ValueError("Limit pozycji musi być dodatni.")

    analysis = analyze_portfolio(connection)
    reserve = available_cash * reserve_pct / 100
    deployable = max(0.0, available_cash - reserve)
    portfolio_after_cash = analysis["total_value"] + available_cash

    candidates = [
        row for row in analysis["positions"]
        if row["current_price"] > 0
        and row["decision"] in {
            "DOKUPUJ ZGODNIE Z PLANEM",
            "TRZYMAJ",
            "OBSERWUJ",
        }
        and row["risk"]["score"] >= 55
        and row["confidence"] >= 55
    ]
    candidates.sort(
        key=lambda row: (
            row["decision"] == "DOKUPUJ ZGODNIE Z PLANEM",
            row["total_score"],
            row["strategy"]["score"],
        ),
        reverse=True,
    )

    rows = []
    remaining = deployable
    candidate_count = max(1, len(candidates))

    for row in candidates:
        if remaining <= 0:
            break

        current_value = row["value_pln"]
        max_value = portfolio_after_cash * max_position_pct / 100
        capacity = max(0.0, max_value - current_value)

        tranche_cap = deployable * max_tranche_pct / 100
        equal_share = deployable / candidate_count
        proposed = min(remaining, capacity, max(tranche_cap, equal_share))

        if row["decision"] == "OBSERWUJ" and row["watch_signal"] not in {
            "KUP 1", "KUP 2", "KUP 3", "BLISKO ZAKUPU",
        }:
            proposed = 0.0

        price_pln = row["current_price"]
        if row["currency"] != "PLN":
            quote_value = row["value_pln"] / row["shares"] if row["shares"] else 0
            price_pln = quote_value

        quantity = math.floor(proposed / price_pln) if price_pln > 0 else 0
        amount = quantity * price_pln

        if quantity <= 0:
            action = "CZEKAJ"
            amount = 0.0
        elif row["watch_signal"] in {"KUP 1", "KUP 2", "KUP 3"}:
            action = "KUP TRANSZĘ"
        else:
            action = "LIMIT / OBSERWUJ"

        projected_value = current_value + amount
        projected_weight = (
            projected_value / portfolio_after_cash * 100
            if portfolio_after_cash > 0 else 0
        )

        rows.append(
            {
                "ticker": row["ticker"],
                "name": row["name"],
                "score": row["total_score"],
                "confidence": row["confidence"],
                "decision": row["decision"],
                "signal": row["watch_signal"],
                "action": action,
                "price": row["current_price"],
                "currency": row["currency"],
                "quantity": quantity,
                "amount_pln": amount,
                "current_weight": row["weight_pct"],
                "projected_weight": projected_weight,
            }
        )
        remaining -= amount

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "available_cash": available_cash,
        "reserve_pct": reserve_pct,
        "reserve": reserve,
        "deployable": deployable,
        "allocated": sum(row["amount_pln"] for row in rows),
        "remaining": remaining,
        "max_position_pct": max_position_pct,
        "rows": rows,
    }


def save_cash_plan(
    connection: sqlite3.Connection,
    plan: dict[str, Any],
    user_id: int | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO purchase_plans(
            created_at,available_cash,reserve_pct,max_position_pct,plan_json
        ) VALUES(?,?,?,?,?)
        """,
        (
            plan["created_at"],
            plan["available_cash"],
            plan["reserve_pct"],
            plan["max_position_pct"],
            json.dumps(plan, ensure_ascii=False),
        ),
    )
    plan_id = int(cursor.lastrowid)
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='purchase_plan_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                """
                INSERT OR REPLACE INTO purchase_plan_owners(
                    purchase_plan_id,user_id
                ) VALUES(?,?)
                """,
                (plan_id, int(user_id)),
            )
    connection.commit()
    return plan_id
