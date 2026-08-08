from __future__ import annotations
from typing import Any, Iterable
from app.backend.composite_rating_service import composite_rating_service
from app.backend.composite_data_quality import composite_data_quality


def _as_float(value: Any) -> float | None:
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def _component_score(payload: dict[str, Any], name: str) -> float | None:
    for item in payload.get("components") or []:
        if str(item.get("name") or "").upper() == name:
            return _as_float(item.get("normalized_score"))
    return None


def rank_composite_rating_universe(conn, targets: Iterable[dict[str, Any]], *, limit: int = 100, min_coverage_pct: float = 0.0) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    normalized=[]; seen=set()
    for raw in targets:
        market=str(raw.get("market") or "").strip().upper(); ticker=str(raw.get("ticker") or "").strip().upper(); name=str(raw.get("name") or "").strip()
        if not market or not ticker or (market,ticker) in seen: continue
        seen.add((market,ticker)); normalized.append({"market":market,"ticker":ticker,"name":name})
    for target in normalized:
        try:
            result=composite_rating_service(conn, market=target["market"], ticker=target["ticker"])
        except Exception as exc:
            errors.append({"market":target["market"],"ticker":target["ticker"],"error":str(exc)}); continue
        coverage=_as_float(result.get("coverage_pct")) or 0.0
        if coverage < float(min_coverage_pct): continue
        items.append({
            "market":target["market"],"ticker":target["ticker"],"name":target["name"],
            "score":_as_float(result.get("score")),"rating":str(result.get("rating") or "INCOMPLETE"),
            "coverage_pct":coverage,"confidence_pct":_as_float(result.get("confidence_pct")) or 0.0,
            "available_components":int(result.get("available_components") or 0),"total_components":int(result.get("total_components") or 4),
            "valuation_score":_component_score(result,"VALUATION"),"financial_health_score":_component_score(result,"FINANCIAL_HEALTH"),
            "growth_score":_component_score(result,"GROWTH"),"quality_score":_component_score(result,"QUALITY"),
        })
    for item in items:
        item.update(composite_data_quality(item))
    items.sort(key=lambda r:(r["score"] is None, -(r["score"] if r["score"] is not None else -1), -r["coverage_pct"], -r["confidence_pct"], r["market"], r["ticker"]))
    bounded=max(1,min(int(limit or 100),500)); items=items[:bounded]
    return {"items":items,"count":len(items),"universe_count":len(normalized),"error_count":len(errors),"errors":errors,"min_coverage_pct":float(min_coverage_pct),"limit":bounded}
