from __future__ import annotations

import json

import sqlite3
from typing import Any, Callable

from app.backend.altman import altman_z_score
from app.backend.beneish import beneish_m_score
from app.backend.composite_rating_adapters import composite_rating_from_engines
from app.backend.financial_growth import growth_summary
from app.backend.financial_health_score import financial_health_score
from app.backend.financial_ratios import latest_ratios
from app.backend.piotroski import piotroski_f_score


def _safe_call(
    name: str,
    runner: Callable[[], Any],
) -> tuple[Any | None, dict[str, str] | None]:
    try:
        return runner(), None
    except Exception as exc:
        return None, {
            "component": name,
            "error": str(exc),
        }



def _fair_value_model_map_rc181e_fix2(models_json):
    try:
        raw = json.loads(models_json or "[]")
    except Exception:
        return {}

    result = {}
    if not isinstance(raw, list):
        return result

    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(
            item.get("model") or ""
        ).strip().upper()
        try:
            value = float(item.get("fair_value"))
        except (TypeError, ValueError):
            continue
        if name and value > 0:
            result[name] = value
    return result


def _fair_value_stability_guard_rc181e_fix2(
    latest,
    previous=None,
):
    raw_conf = int(
        latest.get("confidence_score")
        or latest.get("confidence")
        or 0
    )
    latest_fv = float(
        latest.get("proposed_fair_value")
        or latest.get("fair_value")
        or 0.0
    )
    models = _fair_value_model_map_rc181e_fix2(
        latest.get("models_json")
    )

    flags = []
    change_pct = None
    model_set_changed = False
    dispersion_pct = None
    outlier_model = ""

    values = list(models.values())
    if len(values) >= 2 and latest_fv > 0:
        dispersion_pct = (
            (max(values) - min(values))
            / latest_fv
            * 100.0
        )
        ordered = sorted(values)
        mid = len(ordered) // 2
        median = (
            ordered[mid]
            if len(ordered) % 2
            else (
                ordered[mid - 1] + ordered[mid]
            ) / 2.0
        )

        if median > 0:
            outlier_model, outlier_value = max(
                models.items(),
                key=lambda pair: abs(
                    pair[1] / median - 1.0
                ),
            )
            if abs(
                outlier_value / median - 1.0
            ) >= 0.35:
                flags.append(
                    f"OUTLIER_MODEL:{outlier_model}"
                )
            else:
                outlier_model = ""

    if (
        dispersion_pct is not None
        and dispersion_pct >= 60.0
    ):
        flags.append("HIGH_MODEL_DISPERSION")

    if previous:
        prev_fv = float(
            previous.get("proposed_fair_value")
            or previous.get("fair_value")
            or 0.0
        )
        prev_models = _fair_value_model_map_rc181e_fix2(
            previous.get("models_json")
        )

        if prev_fv > 0 and latest_fv > 0:
            change_pct = (
                latest_fv / prev_fv - 1.0
            ) * 100.0
            if abs(change_pct) >= 15.0:
                flags.append(
                    "LARGE_FAIR_VALUE_CHANGE"
                )

        model_set_changed = (
            set(models) != set(prev_models)
        )
        if model_set_changed:
            flags.append("MODEL_SET_CHANGED")

    effective = raw_conf
    status = "STABLE"

    if flags:
        status = "UNSTABLE"
        effective = min(effective, 70)

    if "HIGH_MODEL_DISPERSION" in flags:
        effective = min(effective, 60)

    if (
        "MODEL_SET_CHANGED" in flags
        and "LARGE_FAIR_VALUE_CHANGE" in flags
    ):
        effective = min(effective, 55)

    return {
        "stability_status": status,
        "stability_flags": flags,
        "raw_confidence_score": raw_conf,
        "effective_confidence_score": effective,
        "fair_value_change_pct": (
            round(change_pct, 1)
            if change_pct is not None
            else None
        ),
        "model_set_changed": model_set_changed,
        "model_dispersion_pct": (
            round(dispersion_pct, 1)
            if dispersion_pct is not None
            else None
        ),
        "outlier_model": outlier_model,
    }


def _fair_value_stability_from_db_rc181e_fix2(
    connection,
    market,
    ticker,
):
    """Compare latest FV against the previous DISTINCT valuation state."""
    try:
        rows = connection.execute(
            """
            SELECT
                proposed_fair_value,
                confidence_score,
                models_json,
                fundamentals_updated_at,
                created_at
            FROM fair_value_proposals
            WHERE UPPER(market)=UPPER(?)
              AND UPPER(ticker)=UPPER(?)
            ORDER BY id DESC
            LIMIT 20
            """,
            (market, ticker),
        ).fetchall()
    except Exception:
        return None

    if not rows:
        return None

    def payload(row):
        return {
            "proposed_fair_value": row[0],
            "confidence_score": row[1],
            "models_json": row[2],
            "fundamentals_updated_at": row[3],
            "created_at": row[4],
        }

    latest = payload(rows[0])
    previous = None
    latest_signature = (
        round(float(latest.get("proposed_fair_value") or 0.0), 6),
        str(latest.get("models_json") or ""),
        str(latest.get("fundamentals_updated_at") or ""),
    )

    for row in rows[1:]:
        candidate = payload(row)
        candidate_signature = (
            round(float(candidate.get("proposed_fair_value") or 0.0), 6),
            str(candidate.get("models_json") or ""),
            str(candidate.get("fundamentals_updated_at") or ""),
        )
        if candidate_signature != latest_signature:
            previous = candidate
            break

    result = _fair_value_stability_guard_rc181e_fix2(
        latest,
        previous,
    )
    result["created_at"] = latest.get("created_at")
    result["fundamentals_updated_at"] = latest.get("fundamentals_updated_at")
    result["previous_distinct_found"] = previous is not None
    result["previous_fair_value"] = (
        previous.get("proposed_fair_value") if previous is not None else None
    )
    result["previous_created_at"] = (
        previous.get("created_at") if previous is not None else None
    )
    return result

def _latest_fair_value_raw_rc181e_fix2(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    """Return latest usable Fair Value proposal without mutating state."""
    try:
        row = connection.execute(
            """
            SELECT proposed_fair_value, current_price, confidence_score,
                   status, created_at
            FROM fair_value_proposals
            WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """,
            (market, ticker),
        ).fetchone()
    except sqlite3.OperationalError:
        return None

    if row is None:
        return None

    if isinstance(row, sqlite3.Row):
        data = dict(row)
    else:
        data = {
            "proposed_fair_value": row[0],
            "current_price": row[1],
            "confidence_score": row[2],
            "status": row[3],
            "created_at": row[4],
        }

    return {
        "fair_value": data.get("proposed_fair_value"),
        "market_price": data.get("current_price"),
        "confidence_pct": data.get("confidence_score"),
        "source": "FAIR_VALUE_PROPOSAL",
        "created_at": data.get("created_at") or "",
        "explanation": (
            f"Status {data.get('status') or 'UNKNOWN'}"
            + (f" · {data.get('created_at')}" if data.get("created_at") else "")
        ),
    }



def _latest_fair_value(connection, *, market: str, ticker: str):
    result = _latest_fair_value_raw_rc181e_fix2(
        connection,
        market=market,
        ticker=ticker,
    )
    if not isinstance(result, dict):
        return result

    stability = _fair_value_stability_from_db_rc181e_fix2(
        connection,
        market,
        ticker,
    )
    if not stability:
        return result

    enriched = dict(result)
    enriched.update(stability)

    effective = stability.get(
        "effective_confidence_score"
    )
    raw = stability.get("raw_confidence_score")

    if effective is not None:
        if "confidence" in enriched:
            enriched["confidence"] = effective
        if "confidence_score" in enriched:
            enriched["confidence_score"] = effective
        # RC1.8.1e FIX3 — confidence_pct propagation
        enriched["confidence_pct"] = effective

    enriched["raw_confidence_score"] = raw
    enriched["effective_confidence_score"] = effective
    return enriched

def _growth_payload(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    summary = growth_summary(
        connection,
        market=market,
        ticker=ticker,
        period_type="ANNUAL",
    )
    metrics = summary.get("metrics") or []
    by_metric = {
        str(item.get("metric") or ""): item
        for item in metrics
        if isinstance(item, dict)
    }

    values: list[float] = []
    for metric_name in ("revenue", "net_income", "free_cash_flow"):
        item = by_metric.get(metric_name) or {}
        value = (
            item.get("cagr_3y_pct")
            if item.get("cagr_3y_pct") is not None
            else item.get("yoy_pct")
        )
        if value is not None:
            values.append(float(value))

    if not values:
        return None

    average_growth = sum(values) / len(values)
    return {
        "revenue_growth_pct": (
            (by_metric.get("revenue") or {}).get("cagr_3y_pct")
            if (by_metric.get("revenue") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("revenue") or {}).get("yoy_pct")
        ),
        "earnings_growth_pct": (
            (by_metric.get("net_income") or {}).get("cagr_3y_pct")
            if (by_metric.get("net_income") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("net_income") or {}).get("yoy_pct")
        ),
        "free_cash_flow_growth_pct": (
            (by_metric.get("free_cash_flow") or {}).get("cagr_3y_pct")
            if (by_metric.get("free_cash_flow") or {}).get("cagr_3y_pct") is not None
            else (by_metric.get("free_cash_flow") or {}).get("yoy_pct")
        ),
        "coverage_pct": round(len(values) / 3.0 * 100.0, 1),
        "source": "FINANCIAL_GROWTH",
        "explanation": f"Średni dostępny wzrost: {average_growth:.2f}%.",
    }


def _quality_ratio_payload(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any] | None:
    ratios = latest_ratios(
        connection,
        market=market,
        ticker=ticker,
        period_type="ANNUAL",
    )
    item = ratios.get("item") if isinstance(ratios, dict) else None
    if not item:
        return None

    scores: list[float] = []

    roe = item.get("roe_pct")
    if roe is not None:
        scores.append(max(0.0, min(100.0, 50.0 + float(roe) * 2.0)))

    roic = item.get("roic_pct")
    if roic is not None:
        scores.append(max(0.0, min(100.0, 50.0 + float(roic) * 2.0)))

    current_ratio = item.get("current_ratio")
    if current_ratio is not None:
        scores.append(max(0.0, min(100.0, float(current_ratio) / 2.0 * 100.0)))

    debt_to_equity = item.get("debt_to_equity")
    if debt_to_equity is not None:
        scores.append(max(0.0, min(100.0, 100.0 - float(debt_to_equity) * 50.0)))

    if not scores:
        return None

    return {
        "quality_score": round(sum(scores) / len(scores), 3),
        "coverage_pct": round(len(scores) / 4.0 * 100.0, 1),
        "source": "FINANCIAL_RATIOS",
    }




def _usable_financial_health(value: Any) -> bool:
    """True only when Financial Health exposes a Composite-usable score."""
    if value is None:
        return False
    if isinstance(value, dict):
        return value.get("score") is not None
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump().get("score") is not None
        except Exception:
            return False
    return getattr(value, "score", None) is not None


def _diagnostic_entry(
    component: str,
    *,
    available: bool,
    message: str,
    action: str | None = None,
    source: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    return {
        "component": component,
        "status": status or ("AVAILABLE" if available else "MISSING"),
        "available": bool(available),
        "message": message,
        "action": action,
        "source": source,
    }


def _build_component_diagnostics(
    *,
    valuation: Any,
    financial_health: Any,
    growth: Any,
    piotroski: Any,
    altman: Any,
    beneish: Any,
    ratios: Any,
    errors: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """Explain why each Composite Rating pillar is or is not available."""
    error_by_component = {
        str(item.get("component") or "").upper(): str(item.get("error") or "")
        for item in errors
    }

    diagnostics: list[dict[str, Any]] = []

    valuation_error = error_by_component.get("VALUATION")
    if valuation_error:
        diagnostics.append(_diagnostic_entry(
            "VALUATION",
            available=False,
            status="ERROR",
            message=f"Błąd źródła wyceny: {valuation_error}",
            action="Sprawdź dane Fair Value oraz ostatnią propozycję wyceny.",
            source="FAIR_VALUE_PROPOSAL",
        ))
    elif valuation is None:
        diagnostics.append(_diagnostic_entry(
            "VALUATION",
            available=False,
            message="Brak użytecznej propozycji Fair Value dla instrumentu.",
            action="Wylicz Fair Value lub utwórz propozycję wyceny z aktualnym kursem.",
            source="FAIR_VALUE_PROPOSAL",
        ))
    else:
        diagnostics.append(_diagnostic_entry(
            "VALUATION",
            available=True,
            message="Dostępna jest propozycja Fair Value używana przez Composite Rating.",
            source="FAIR_VALUE_PROPOSAL",
        ))

    health_error = error_by_component.get("FINANCIAL_HEALTH")
    if health_error:
        diagnostics.append(_diagnostic_entry(
            "FINANCIAL_HEALTH",
            available=False,
            status="ERROR",
            message=f"Financial Health zwrócił błąd: {health_error}",
            action="Sprawdź kompletność sprawozdań finansowych i uruchom ponownie analizę Financial Health.",
            source="FINANCIAL_HEALTH",
        ))
    elif not _usable_financial_health(financial_health):
        diagnostics.append(_diagnostic_entry(
            "FINANCIAL_HEALTH",
            available=False,
            message="Financial Health ma raport, ale nie ma jeszcze użytecznego score dla Composite Rating.",
            action="Zaimportuj lub uzupełnij dane wymagane przez Piotroski, Altman lub Beneish; częściowy Piotroski z wynikiem może już zasilić komponent.",
            source="FINANCIAL_HEALTH",
        ))
    else:
        diagnostics.append(_diagnostic_entry(
            "FINANCIAL_HEALTH",
            available=True,
            message="Financial Health ma użyteczny score i zasila Composite Rating.",
            source="FINANCIAL_HEALTH",
        ))

    growth_error = error_by_component.get("GROWTH")
    if growth_error:
        diagnostics.append(_diagnostic_entry(
            "GROWTH",
            available=False,
            status="ERROR",
            message=f"Growth Engine zwrócił błąd: {growth_error}",
            action="Sprawdź historię rocznych przychodów, zysku netto i wolnych przepływów pieniężnych.",
            source="FINANCIAL_GROWTH",
        ))
    elif growth is None:
        diagnostics.append(_diagnostic_entry(
            "GROWTH",
            available=False,
            message="Brak wystarczającej historii wzrostu do zbudowania komponentu Growth.",
            action="Potrzebne są roczne dane historyczne dla revenue, net income lub free cash flow.",
            source="FINANCIAL_GROWTH",
        ))
    else:
        diagnostics.append(_diagnostic_entry(
            "GROWTH",
            available=True,
            message="Growth Engine ma wystarczające dane i zasila Composite Rating.",
            source="FINANCIAL_GROWTH",
        ))

    quality_sources: list[str] = []
    if piotroski is not None:
        quality_sources.append("PIOTROSKI")
    if ratios is not None:
        quality_sources.append("RATIOS")

    quality_errors = [
        error_by_component[name]
        for name in ("PIOTROSKI", "RATIOS")
        if error_by_component.get(name)
    ]
    if quality_errors and not quality_sources:
        diagnostics.append(_diagnostic_entry(
            "QUALITY",
            available=False,
            status="ERROR",
            message="Quality nie może zostać policzony: " + " | ".join(quality_errors),
            action="Sprawdź dane wymagane przez Piotroski oraz roczne wskaźniki finansowe.",
            source="PIOTROSKI+RATIOS",
        ))
    elif not quality_sources:
        diagnostics.append(_diagnostic_entry(
            "QUALITY",
            available=False,
            message="Brak Piotroski F-Score i użytecznych wskaźników jakościowych.",
            action="Zaimportuj pełne roczne sprawozdania, aby policzyć Piotroski i Financial Ratios.",
            source="PIOTROSKI+RATIOS",
        ))
    else:
        diagnostics.append(_diagnostic_entry(
            "QUALITY",
            available=True,
            message="Quality jest liczony na podstawie: " + ", ".join(quality_sources) + ".",
            source="+".join(quality_sources),
        ))

    # Altman/Beneish are not separate Composite pillars, but they help explain
    # why quality/health analysis may remain partial.
    support_notes: list[str] = []
    if altman is None:
        support_notes.append("Altman: brak")
    if beneish is None:
        support_notes.append("Beneish: brak")
    if support_notes:
        for item in diagnostics:
            if item["component"] == "FINANCIAL_HEALTH":
                item["message"] += " " + "; ".join(support_notes) + "."
                break

    return diagnostics

def composite_rating_service(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
) -> dict[str, Any]:
    """Calculate Composite Rating for one real instrument.

    The service is read-only. Each engine is isolated: failure of one engine
    reduces coverage but does not prevent a partial Composite Rating.
    """
    market = str(market or "").strip().upper()
    ticker = str(ticker or "").strip().upper()
    if not market or not ticker:
        raise ValueError("Rynek i ticker są wymagane.")

    errors: list[dict[str, str]] = []

    valuation, error = _safe_call(
        "VALUATION",
        lambda: _latest_fair_value(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    health, error = _safe_call(
        "FINANCIAL_HEALTH",
        lambda: financial_health_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    growth, error = _safe_call(
        "GROWTH",
        lambda: _growth_payload(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    piotroski, error = _safe_call(
        "PIOTROSKI",
        lambda: piotroski_f_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    altman, error = _safe_call(
        "ALTMAN",
        lambda: altman_z_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    beneish, error = _safe_call(
        "BENEISH",
        lambda: beneish_m_score(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    ratios, error = _safe_call(
        "RATIOS",
        lambda: _quality_ratio_payload(
            connection,
            market=market,
            ticker=ticker,
        ),
    )
    if error:
        errors.append(error)

    def _latest_quote_context() -> dict[str, Any]:
        """Return price and timestamp from the same latest quote row."""
        try:
            row = connection.execute(
                """
                SELECT price, quote_time
                FROM quotes
                WHERE UPPER(ticker)=UPPER(?)
                ORDER BY quote_time DESC
                LIMIT 1
                """,
                (ticker,),
            ).fetchone()
        except (AttributeError, TypeError, sqlite3.Error):
            return {"current_price": None, "quote_time": ""}

        if row is None:
            return {"current_price": None, "quote_time": ""}

        if isinstance(row, sqlite3.Row):
            price_value = row["price"]
            quote_time = row["quote_time"]
        else:
            price_value = row[0]
            quote_time = row[1]

        try:
            current_price = float(price_value)
        except (TypeError, ValueError):
            current_price = None

        if current_price is not None and current_price <= 0:
            current_price = None

        return {
            "current_price": current_price,
            "quote_time": str(quote_time or ""),
        }

    quote_context = _latest_quote_context()

    decision_valuation = valuation
    if isinstance(valuation, dict):
        decision_valuation = dict(valuation)
        valuation_price = (
            valuation.get("market_price")
            or valuation.get("current_price")
        )
        canonical_price = quote_context.get("current_price") or valuation_price
        decision_valuation["market_price"] = canonical_price
        decision_valuation["current_price"] = canonical_price
        decision_valuation["price_at_valuation"] = valuation_price

    result = composite_rating_from_engines(
        valuation=decision_valuation,
        financial_health=health,
        growth=growth,
        piotroski=piotroski,
        altman=altman,
        beneish=beneish,
        ratios=ratios,
    )

    diagnostics = _build_component_diagnostics(
        valuation=decision_valuation,
        financial_health=health,
        growth=growth,
        piotroski=piotroski,
        altman=altman,
        beneish=beneish,
        ratios=ratios,
        errors=errors,
    )

    valuation_context = None
    if isinstance(decision_valuation, dict):
        valuation_context = {
            "current_price": decision_valuation.get("market_price") or decision_valuation.get("current_price"),
            "fair_value": decision_valuation.get("fair_value") or decision_valuation.get("proposed_fair_value"),
            "confidence_pct": decision_valuation.get("confidence_pct") or decision_valuation.get("confidence_score"),
            "source": decision_valuation.get("source") or "FAIR_VALUE_PROPOSAL",
            "created_at": decision_valuation.get("created_at") or "",
        }

    def _latest_timestamp(sql: str, params: tuple[str, ...]) -> str:
        try:
            row = connection.execute(sql, params).fetchone()
        except (AttributeError, TypeError, sqlite3.Error):
            # Freshness metadata is advisory. Legacy callers and unit tests may
            # provide non-SQL connection stand-ins; missing recency data must
            # degrade to PARTIAL instead of aborting the composite decision.
            return ""
        if row is None:
            return ""
        value = row[0] if not isinstance(row, sqlite3.Row) else row[0]
        return str(value or "")

    recency_context = {
        "quote_time": quote_context.get("quote_time") or "",
        "fundamentals_updated_at": _latest_timestamp(
            "SELECT updated_at FROM fundamentals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY updated_at DESC LIMIT 1",
            (market, ticker),
        ),
        "fair_value_created_at": _latest_timestamp(
            "SELECT created_at FROM fair_value_proposals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY created_at DESC, id DESC LIMIT 1",
            (market, ticker),
        ),
    }

    return {
        "market": market,
        "ticker": ticker,
        **result,
        "valuation_context": valuation_context,
        "recency_context": recency_context,
        "errors": errors,
        "diagnostics": diagnostics,
        "engine_status": {
            "valuation": valuation is not None,
            "financial_health": _usable_financial_health(health),
            "growth": growth is not None,
            "piotroski": piotroski is not None,
            "altman": altman is not None,
            "beneish": beneish is not None,
            "ratios": ratios is not None,
        },
    }
