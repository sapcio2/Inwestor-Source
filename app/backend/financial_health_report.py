from __future__ import annotations

import sqlite3
from typing import Any, Callable

from app.backend.altman import altman_z_score
from app.backend.beneish import beneish_m_score
from app.backend.financial_health import financial_health_context
from app.backend.piotroski import piotroski_f_score

REPORT_VERSION = "FINANCIAL_HEALTH_REPORT_V1"


def _model_entry(*, name: str, result: dict[str, Any] | None, error: str = "") -> dict[str, Any]:
    if result is None:
        return {
            "name": name,
            "status": "ERROR",
            "complete": False,
            "coverage_pct": 0.0,
            "error": str(error or "Unknown model error"),
            "result": None,
        }
    complete = bool(result.get("complete"))
    try:
        coverage = float(result.get("coverage_pct") or 0.0)
    except (TypeError, ValueError):
        coverage = 0.0
    return {
        "name": name,
        "status": "COMPLETE" if complete else "INCOMPLETE",
        "complete": complete,
        "coverage_pct": round(max(0.0, min(coverage, 100.0)), 1),
        "error": "",
        "result": result,
    }


def _run_model(
    name: str,
    runner: Callable[..., dict[str, Any]],
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    try:
        result = runner(connection, market=market, ticker=ticker)
    except Exception as exc:
        return _model_entry(name=name, result=None, error=str(exc))
    return _model_entry(name=name, result=result)


def _unique_warnings(models: dict[str, dict[str, Any]]) -> list[str]:
    warnings: list[str] = []
    seen: set[str] = set()
    for entry in models.values():
        result = entry.get("result")
        if not isinstance(result, dict):
            continue
        for warning in result.get("warnings") or []:
            text = str(warning or "").strip()
            if text and text not in seen:
                seen.add(text)
                warnings.append(text)
    return warnings


def financial_health_report(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("market and ticker are required")

    context = financial_health_context(connection, market=market, ticker=ticker)

    models = {
        "PIOTROSKI": _run_model("PIOTROSKI", piotroski_f_score, connection, market=market, ticker=ticker),
        "ALTMAN": _run_model("ALTMAN", altman_z_score, connection, market=market, ticker=ticker),
        "BENEISH": _run_model("BENEISH", beneish_m_score, connection, market=market, ticker=ticker),
    }

    complete_models = sum(1 for item in models.values() if item["complete"])
    error_models = sum(1 for item in models.values() if item["status"] == "ERROR")
    coverages = [float(item["coverage_pct"]) for item in models.values()]
    aggregate_coverage_pct = round(sum(coverages) / len(coverages), 1) if coverages else 0.0

    if error_models:
        status = "DEGRADED"
    elif complete_models == len(models):
        status = "COMPLETE"
    else:
        status = "PARTIAL"

    return {
        "report_version": REPORT_VERSION,
        "market": market,
        "ticker": ticker,
        "currency": context.get("currency") or "",
        "current_period_end": context.get("current_period_end"),
        "previous_period_end": context.get("previous_period_end"),
        "current_fiscal_year": context.get("current_fiscal_year"),
        "previous_fiscal_year": context.get("previous_fiscal_year"),
        "status": status,
        "complete": complete_models == len(models) and error_models == 0,
        "complete_models": complete_models,
        "total_models": len(models),
        "error_models": error_models,
        "aggregate_coverage_pct": aggregate_coverage_pct,
        "model_readiness": context.get("model_readiness") or {},
        "models": models,
        "warnings": _unique_warnings(models),
    }
