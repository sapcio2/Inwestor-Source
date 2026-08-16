from __future__ import annotations

from copy import deepcopy
from typing import Any


def _number(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _money(value: Any) -> float:
    return round(max(0.0, _number(value)), 2)


def _walk(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def _portfolio_amounts(portfolio: dict[str, Any]) -> tuple[float, float]:
    summary = portfolio.get("summary") or {}
    cash = portfolio.get("cash") or {}

    available_cash = _number(
        summary.get(
            "available_cash_pln",
            cash.get("available", cash.get("available_pln", 0.0)),
        )
    )
    net_worth = _number(
        summary.get(
            "net_worth_pln",
            summary.get("value_pln", 0.0) + available_cash,
        )
    )
    return max(0.0, available_cash), max(0.0, net_worth)


def _patch_sizing(
    sizing: dict[str, Any],
    *,
    reserve_pct: float,
    available_cash: float,
    net_worth: float,
) -> None:
    required = _money(net_worth * reserve_pct / 100.0)
    deployable = _money(max(0.0, available_cash - required))
    missing = _money(max(0.0, required - available_cash))

    sizing["available_cash"] = _money(available_cash)
    sizing["required_cash_buffer_amount"] = required
    sizing["max_affordable_amount"] = deployable
    sizing["missing_cash_to_start_purchase"] = missing

    standard = _number(sizing.get("standard_amount"))
    if standard > 0:
        sizing["missing_cash_for_standard_amount"] = _money(
            max(0.0, standard - deployable)
        )
        sizing["standard_amount_usage_pct"] = round(
            min(100.0, deployable / standard * 100.0),
            2,
        )

    blocking = str(sizing.get("blocking_reason") or "")
    summary = str(sizing.get("summary") or "")

    if missing <= 0.0 and deployable > 0.0:
        if "bufor gotówki blokuje" in blocking.lower():
            sizing["blocking_reason"] = (
                "Ustawiony zapas gotówki nie blokuje zakupu; "
                "pozostałe warunki wymagają oceny."
            )
        if (
            "nie ma wolnej kwoty ponad wymagany bufor" in summary.lower()
            or ("brakuje" in summary.lower() and "bufor" in summary.lower())
        ):
            sizing["summary"] = (
                f"Ustawiony zapas gotówki {reserve_pct:.2f}% pozostawia "
                f"około {deployable:.2f} PLN do wykorzystania. "
                "Pozostałe limity transakcji są oceniane niezależnie."
            )


def _patch_action_plan(
    plan: dict[str, Any],
    *,
    reserve_pct: float,
    required: float,
    missing: float,
) -> None:
    steps = plan.get("steps")
    if not isinstance(steps, list):
        return

    for step in steps:
        if not isinstance(step, dict):
            continue
        title = str(step.get("title") or "")
        if title == "Utrzymuj minimalny bufor":
            step["detail"] = (
                f"Minimalny zapas użytkownika wynosi {reserve_pct:.2f}% "
                f"({required:.2f} PLN)."
            )
        elif title == "Odbuduj bufor gotówki":
            if missing > 0:
                step["detail"] = (
                    f"Do osiągnięcia ustawionego zapasu gotówki "
                    f"brakuje około {missing:.2f} PLN."
                )
            else:
                step["title"] = "Zapas gotówki jest zachowany"
                step["detail"] = (
                    f"Ustawiony zapas {reserve_pct:.2f}% jest obecnie "
                    "spełniony; gotówka nie jest samodzielną blokadą."
                )



def _is_cash_buffer_reason(item: dict[str, Any]) -> bool:
    code = str(item.get("code") or "").strip().upper()
    title = str(item.get("title") or "").strip().lower()
    detail = str(item.get("detail") or "").strip().lower()
    combined = f"{title} {detail}"

    if code == "TRANSACTION_SIZING":
        return any(
            token in combined
            for token in (
                "bufor gotówki",
                "zapas gotówki",
                "zachowaniem bufora",
                "brakuje",
            )
        )

    return any(
        token in combined
        for token in (
            "bufor gotówki nie pozwala",
            "zachowaniem bufora",
            "brakuje około",
        )
    )


def _patch_explainability(
    explanation: dict[str, Any],
    *,
    reserve_pct: float,
    required: float,
    missing: float,
) -> None:
    caution = explanation.get("caution_reasons")
    if not isinstance(caution, list):
        return

    result: list[Any] = []
    for item in caution:
        if not isinstance(item, dict) or not _is_cash_buffer_reason(item):
            result.append(item)
            continue

        if missing <= 0.0:
            # The user's own reserve is already satisfied, so a cash-buffer
            # caution would contradict transaction_sizing/action_plan.
            continue

        patched = deepcopy(item)
        patched["title"] = "Zapas gotówki ogranicza obecnie zakup"
        patched["detail"] = (
            f"Do osiągnięcia ustawionego zapasu {reserve_pct:.2f}% "
            f"brakuje około {missing:.2f} PLN "
            f"(wymagany zapas {required:.2f} PLN)."
        )
        result.append(patched)

    for index, item in enumerate(result, start=1):
        if isinstance(item, dict) and "order" in item:
            item["order"] = index

    explanation["caution_reasons"] = result


def apply_user_cash_reserve_to_advisor(
    snapshot: dict[str, Any],
    *,
    portfolio: dict[str, Any],
    reserve_pct: float | None,
) -> dict[str, Any]:
    if reserve_pct is None:
        return snapshot

    pct = max(0.0, min(90.0, _number(reserve_pct)))
    available_cash, net_worth = _portfolio_amounts(portfolio)
    if net_worth <= 0:
        return snapshot

    result = deepcopy(snapshot)
    required = _money(net_worth * pct / 100.0)
    missing = _money(max(0.0, required - available_cash))

    seen_sizing: set[int] = set()
    for node in _walk(result):
        sizing = node.get("transaction_sizing")
        if isinstance(sizing, dict) and id(sizing) not in seen_sizing:
            _patch_sizing(
                sizing,
                reserve_pct=pct,
                available_cash=available_cash,
                net_worth=net_worth,
            )
            seen_sizing.add(id(sizing))

        plan = node.get("action_plan_steps")
        if isinstance(plan, dict):
            _patch_action_plan(
                plan,
                reserve_pct=pct,
                required=required,
                missing=missing,
            )

        for explanation_key in ("advisor_explainability", "explainability"):
            explanation = node.get(explanation_key)
            if isinstance(explanation, dict):
                _patch_explainability(
                    explanation,
                    reserve_pct=pct,
                    required=required,
                    missing=missing,
                )

    return result
