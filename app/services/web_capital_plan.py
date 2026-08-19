from __future__ import annotations

from typing import Any

from app.decision.capital_management import settings, user_cash_reserve_pct


def _number(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else float(default)
    except (TypeError, ValueError):
        return float(default)


def build_web_capital_plan(connection, *, user_id: int, portfolio: dict[str, Any]) -> dict[str, Any]:
    """User-scoped, read-only capital-plan preview for Web."""
    user_id = int(user_id)
    if user_id <= 0:
        raise ValueError("capital plan requires current user")

    summary = dict(portfolio.get("summary") or {})
    cash = dict(portfolio.get("cash") or {})
    positions = list(portfolio.get("positions") or [])

    available_cash = max(0.0, _number(summary.get("available_cash_pln", cash.get("available", 0.0))))
    portfolio_value = max(0.0, _number(summary.get("value_pln", 0.0)))

    config = dict(settings(connection))
    reserve_pct = max(0.0, min(90.0, _number(user_cash_reserve_pct(connection, user_id))))
    max_position_pct = max(0.0, min(100.0, _number(config.get("max_position_pct", 12.0), 12.0)))

    reserve = available_cash * reserve_pct / 100.0
    deployable = max(0.0, available_cash - reserve)
    projected_base = portfolio_value + deployable

    rows = []
    total_capacity = 0.0
    for raw in positions:
        item = dict(raw)
        value_pln = max(0.0, _number(item.get("value_pln", 0.0)))
        current_weight = max(0.0, _number(item.get("position_weight_pct", item.get("weight_pct", 0.0))))
        max_value = projected_base * max_position_pct / 100.0 if projected_base > 0 and max_position_pct > 0 else 0.0
        capacity = max(0.0, max_value - value_pln)

        if max_position_pct <= 0:
            status = "BRAK_LIMITU"
        elif current_weight > max_position_pct + 0.01:
            status = "PRZEWAŻONA"
            capacity = 0.0
        elif current_weight >= max(0.0, max_position_pct - 2.0):
            status = "W NORMIE"
        else:
            status = "PONIŻEJ LIMITU"

        total_capacity += capacity
        rows.append({
            "market": str(item.get("market") or "").upper(),
            "ticker": str(item.get("ticker") or "").upper(),
            "name": str(item.get("name") or ""),
            "account_number": str(item.get("account_number") or ""),
            "account_type": str(item.get("account_type") or ""),
            "value_pln": value_pln,
            "current_weight_pct": current_weight,
            "max_weight_pct": max_position_pct,
            "status": status,
            "max_add_capacity_pln": capacity,
            "planned_amount_pln": 0.0,
        })

    planned = 0.0
    if deployable > 0 and total_capacity > 0:
        for item in rows:
            capacity = _number(item["max_add_capacity_pln"])
            if capacity <= 0:
                continue
            amount = min(capacity, deployable * capacity / total_capacity)
            item["planned_amount_pln"] = amount
            planned += amount

    planned = min(planned, deployable)
    remaining = max(0.0, deployable - planned)
    rows.sort(key=lambda item: (-_number(item["planned_amount_pln"]), -_number(item["max_add_capacity_pln"]), item["ticker"]))

    warnings = []
    if available_cash <= 0:
        warnings.append("Brak dostępnej gotówki do planowania.")
    elif deployable <= 0:
        warnings.append("Cała dostępna gotówka pozostaje w wymaganej rezerwie.")
    if not rows:
        warnings.append("Brak prywatnych pozycji użytkownika do analizy.")

    return {
        "status": "OK",
        "read_only": True,
        "informational_only": True,
        "creates_orders": False,
        "changes_decisions": False,
        "allocation_mode": "CAPACITY_ONLY",
        "user_id": user_id,
        "available_cash_pln": available_cash,
        "reserve_pct": reserve_pct,
        "reserve_pln": reserve,
        "deployable_pln": deployable,
        "planned_pln": planned,
        "remaining_pln": remaining,
        "portfolio_value_pln": portfolio_value,
        "position_count": len(rows),
        "max_position_pct": max_position_pct,
        "positions": rows,
        "warnings": warnings,
        "notice": (
            "Plan ma charakter analityczny. Kwoty oznaczają wyłącznie techniczną "
            "pojemność alokacji przy limicie pozycji; nie są sygnałem KUP, "
            "nie zmieniają Decision Center i nie tworzą zleceń."
        ),
    }
