from __future__ import annotations

from copy import deepcopy
from typing import Any

from app.backend.user_dashboard_scope_fix71 import restore_nonempty_user_context
from app.backend.advisor_cash_reserve_scope import apply_user_cash_reserve_to_advisor


_PRIVATE_NUMERIC_KEYS = {
    "available_cash",
    "available_cash_pln",
    "cash_available",
    "cash_reserved",
    "cash_total",
    "total_cash_pln",
    "reserved_cash_pln",
    "portfolio_value",
    "portfolio_value_pln",
    "value_pln",
    "net_worth_pln",
    "position_count",
    "portfolio_score",
    "largest_position_pct",
    "cash_pct",
}

_PRIVATE_TEXT_KEYS = {
    "ticker",
    "symbol",
    "instrument",
    "largest_position_ticker",
    "portfolio_priority",
    "priority",
    "priority_type",
    "reason",
    "warning",
    "action",
    "recommendation",
    "next_action",
    "next_step",
    "focus_ticker",
    "focus_reason",
    "focus_action",
    "title",
    "message",
    "summary",
    "explanation",
}


def _ticker(value: Any) -> str:
    return str(value or "").strip().upper()


def _item_ticker(item: Any) -> str:
    if not isinstance(item, dict):
        return ""
    for key in ("ticker", "symbol"):
        value = _ticker(item.get(key))
        if value:
            return value
    return ""


def _filter_owned(items: Any, owned: set[str]) -> Any:
    if not isinstance(items, list):
        return items
    if not owned:
        return []
    result = []
    for item in items:
        ticker = _item_ticker(item)
        if ticker and ticker not in owned:
            continue
        result.append(item)
    return result



def _filter_owned_tree(value: Any, owned: set[str]) -> Any:
    if isinstance(value, list):
        result = []
        for item in value:
            if isinstance(item, dict):
                ticker = _item_ticker(item)
                if ticker and ticker not in owned:
                    continue
            scoped = _filter_owned_tree(item, owned)
            if scoped is not None:
                result.append(scoped)
        return result

    if isinstance(value, dict):
        ticker = _item_ticker(value)
        if ticker and ticker not in owned:
            return None
        result = {}
        for key, item in value.items():
            scoped = _filter_owned_tree(item, owned)
            if scoped is not None:
                result[key] = scoped
        return result

    return value


def _empty_private_structure(value: Any) -> Any:
    if isinstance(value, list):
        return []
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            if isinstance(item, list):
                result[key] = []
            elif isinstance(item, dict):
                result[key] = _empty_private_structure(item)
            elif key in _PRIVATE_NUMERIC_KEYS or isinstance(item, (int, float)):
                result[key] = 0
            elif key in _PRIVATE_TEXT_KEYS and isinstance(item, str):
                result[key] = ""
            else:
                result[key] = item
        return result
    return value

def _patch_summary(summary: Any, portfolio: dict[str, Any]) -> Any:
    if not isinstance(summary, dict):
        return summary

    result = deepcopy(summary)
    private = portfolio.get("summary") or {}
    mapping = {
        "position_count": private.get("position_count", 0),
        "portfolio_value": private.get("value_pln", 0.0),
        "portfolio_value_pln": private.get("value_pln", 0.0),
        "value_pln": private.get("value_pln", 0.0),
        "available_cash": private.get("available_cash_pln", 0.0),
        "available_cash_pln": private.get("available_cash_pln", 0.0),
        "cash_total": private.get("total_cash_pln", 0.0),
        "total_cash_pln": private.get("total_cash_pln", 0.0),
        "cash_reserved": private.get("reserved_cash_pln", 0.0),
        "reserved_cash_pln": private.get("reserved_cash_pln", 0.0),
        "net_worth_pln": private.get("net_worth_pln", 0.0),
    }
    for key, value in mapping.items():
        if key in result:
            result[key] = value

    if not portfolio.get("positions"):
        for key in ("largest_position", "largest_position_ticker"):
            if key in result:
                result[key] = ""
        for key in ("largest_position_pct", "portfolio_score", "cash_pct"):
            if key in result:
                result[key] = 0

    return result


def _neutral_recommendation(value: Any, *, empty: bool) -> Any:
    if not empty or not isinstance(value, dict):
        return value
    result = deepcopy(value)
    for key in list(result):
        if key in _PRIVATE_NUMERIC_KEYS:
            result[key] = 0
    for key in ("ticker", "symbol"):
        if key in result:
            result[key] = ""
    if "title" in result:
        result["title"] = "Brak danych portfela"
    if "message" in result:
        result["message"] = "Użytkownik nie ma jeszcze własnych danych portfelowych."
    if "action" in result:
        result["action"] = "Dodaj lub zaimportuj dane własnego rachunku."
    return result


def scope_dashboard_snapshot(
    snapshot: dict[str, Any],
    *,
    portfolio: dict[str, Any],
    financial_health: dict[str, Any] | None = None,
    cash_reserve_pct: float | None = None,
) -> dict[str, Any]:
    scoped = deepcopy(snapshot)
    positions = list(portfolio.get("positions") or [])
    owned = {_ticker(item.get("ticker")) for item in positions if isinstance(item, dict)}
    owned.discard("")
    empty = not owned

    scoped["summary"] = _patch_summary(scoped.get("summary"), portfolio)
    scoped["positions"] = positions

    if empty:
        scoped["ranking"] = _empty_private_structure(scoped.get("ranking"))
        scoped["purchase_plan"] = _empty_private_structure(scoped.get("purchase_plan"))
        scoped["recommendation"] = None
        scoped["action_recommendation"] = None
        scoped["decision_items"] = []
        scoped["decisions"] = []
        scoped["events"] = []
        scoped["ai_advisor"] = None
    else:
        for key in (
            "ranking",
            "purchase_plan",
            "recommendation",
            "action_recommendation",
            "decision_items",
            "decisions",
            "events",
            "ai_advisor",
        ):
            if key in scoped:
                scoped[key] = _filter_owned_tree(scoped.get(key), owned)

    if financial_health is not None:
        scoped["portfolio_health"] = financial_health
    elif empty:
        scoped["portfolio_health"] = None

    scoped = restore_nonempty_user_context(
        scoped,
        snapshot,
        owned=owned,
        financial_health=financial_health,
    )

    scoped = apply_user_cash_reserve_to_advisor(
        scoped,
        portfolio=portfolio,
        reserve_pct=cash_reserve_pct,
    )
    return scoped
