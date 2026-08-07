from __future__ import annotations

import sqlite3
from typing import Any

from app.backend.financial_health import load_statement_pair


REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "DSRI": ("accounts_receivable", "revenue"),
    "GMI": ("gross_profit", "revenue"),
    "AQI": ("current_assets", "property_plant_equipment", "total_assets"),
    "SGI": ("revenue",),
    "DEPI": ("depreciation", "property_plant_equipment"),
    "SGAI": ("sga_expense", "revenue"),
    "LVGI": ("total_liabilities", "total_assets"),
    "TATA": (
        "income_from_continuing_operations",
        "operating_cash_flow",
        "total_assets",
    ),
}


def _number(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_div(numerator: Any, denominator: Any) -> float | None:
    numerator = _number(numerator)
    denominator = _number(denominator)
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def _ratio_of_ratios(
    current_num: Any,
    current_den: Any,
    previous_num: Any,
    previous_den: Any,
) -> float | None:
    current_ratio = _safe_div(current_num, current_den)
    previous_ratio = _safe_div(previous_num, previous_den)
    return _safe_div(current_ratio, previous_ratio)


def _component(
    *,
    code: str,
    label: str,
    value: float | None,
    explanation: str,
    required_fields: list[str],
) -> dict[str, Any]:
    return {
        "code": code,
        "label": label,
        "available": value is not None,
        "value": value,
        "explanation": explanation,
        "required_fields": required_fields,
    }


def _missing_fields(
    current: dict[str, Any],
    previous: dict[str, Any] | None,
    fields: tuple[str, ...],
) -> list[str]:
    missing: list[str] = []
    for field in fields:
        if _number(current.get(field)) is None:
            missing.append(f"current.{field}")
        if previous is None or _number(previous.get(field)) is None:
            missing.append(f"previous.{field}")
    return missing


def beneish_components(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    pair = load_statement_pair(connection, market=market, ticker=ticker)
    current = pair["current"]
    previous = pair["previous"]

    dsri = _ratio_of_ratios(
        current.get("accounts_receivable"),
        current.get("revenue"),
        previous.get("accounts_receivable") if previous else None,
        previous.get("revenue") if previous else None,
    )

    current_gross_margin = _safe_div(current.get("gross_profit"), current.get("revenue"))
    previous_gross_margin = _safe_div(
        previous.get("gross_profit") if previous else None,
        previous.get("revenue") if previous else None,
    )
    gmi = _safe_div(previous_gross_margin, current_gross_margin)

    def asset_quality(statement: dict[str, Any] | None) -> float | None:
        if not statement:
            return None
        current_assets = _number(statement.get("current_assets"))
        ppe = _number(statement.get("property_plant_equipment"))
        total_assets = _number(statement.get("total_assets"))
        if current_assets is None or ppe is None or total_assets in (None, 0):
            return None
        return 1.0 - ((current_assets + ppe) / total_assets)

    aqi = _safe_div(asset_quality(current), asset_quality(previous))

    sgi = _safe_div(
        current.get("revenue"),
        previous.get("revenue") if previous else None,
    )

    def depreciation_rate(statement: dict[str, Any] | None) -> float | None:
        if not statement:
            return None
        depreciation = _number(statement.get("depreciation"))
        ppe = _number(statement.get("property_plant_equipment"))
        if depreciation is None or ppe is None:
            return None
        return _safe_div(depreciation, ppe + depreciation)

    depi = _safe_div(depreciation_rate(previous), depreciation_rate(current))

    sgai = _ratio_of_ratios(
        current.get("sga_expense"),
        current.get("revenue"),
        previous.get("sga_expense") if previous else None,
        previous.get("revenue") if previous else None,
    )

    lvgi = _ratio_of_ratios(
        current.get("total_liabilities"),
        current.get("total_assets"),
        previous.get("total_liabilities") if previous else None,
        previous.get("total_assets") if previous else None,
    )

    continuing_income = _number(current.get("income_from_continuing_operations"))
    operating_cash_flow = _number(current.get("operating_cash_flow"))
    total_assets = _number(current.get("total_assets"))
    tata = None
    if continuing_income is not None and operating_cash_flow is not None:
        tata = _safe_div(continuing_income - operating_cash_flow, total_assets)

    specs = [
        ("DSRI", "Days Sales in Receivables Index", dsri),
        ("GMI", "Gross Margin Index", gmi),
        ("AQI", "Asset Quality Index", aqi),
        ("SGI", "Sales Growth Index", sgi),
        ("DEPI", "Depreciation Index", depi),
        ("SGAI", "SG&A Expenses Index", sgai),
        ("LVGI", "Leverage Index", lvgi),
        ("TATA", "Total Accruals to Total Assets", tata),
    ]

    components: list[dict[str, Any]] = []
    for code, label, value in specs:
        required = REQUIRED_FIELDS[code]
        if code == "TATA":
            missing = [
                f"current.{field}"
                for field in required
                if _number(current.get(field)) is None
            ]
        else:
            missing = _missing_fields(current, previous, required)

        explanation = (
            f"{label} obliczony z raportów "
            f"{previous.get('period_end') if previous else '—'} i {current.get('period_end')}."
            if value is not None
            else "Brak danych wymaganych przez formułę: " + ", ".join(missing)
        )
        components.append(
            _component(
                code=code,
                label=label,
                value=value,
                explanation=explanation,
                required_fields=list(required),
            )
        )

    available_components = sum(1 for item in components if item["available"])
    missing_components = [item["code"] for item in components if not item["available"]]
    warnings = list(pair.get("warnings") or [])
    if missing_components:
        warnings.append(
            "Beneish Foundation: brak kompletu danych dla: "
            + ", ".join(missing_components)
            + ". Brakujące wartości nie są estymowane."
        )

    return {
        "market": pair["market"],
        "ticker": pair["ticker"],
        "current_period_end": current.get("period_end"),
        "previous_period_end": previous.get("period_end") if previous else None,
        "available_components": available_components,
        "max_components": 8,
        "coverage_pct": round(available_components / 8.0 * 100.0, 1),
        "complete": available_components == 8,
        "components": components,
        "warnings": warnings,
    }
