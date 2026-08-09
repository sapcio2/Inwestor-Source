from __future__ import annotations

from typing import Any

from app.backend.composite_data_quality import composite_data_quality
from app.backend.decision_pipeline_guard import apply_decision_pipeline_guard
from app.backend.decision_conviction import calculate_decision_conviction
from app.backend.decision_confidence import calculate_decision_confidence
from app.backend.decision_evidence import build_decision_evidence_context
from app.backend.decision_fair_value_alignment import apply_fair_value_alignment
from app.backend.decision_final_quality import evaluate_final_decision_quality
from app.backend.decision_explainability import build_decision_explanation
from app.backend.decision_actionability import build_decision_actionability
from app.backend.decision_monitoring import build_decision_monitoring
from app.backend.decision_snapshot import build_decision_snapshot, compare_decision_snapshots
from app.backend.decision_freshness import evaluate_decision_freshness
from app.backend.decision_trust_guard import evaluate_decision_trust_guard
from app.backend.decision_refresh_guidance import build_decision_refresh_guidance


def _num(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _component_map(composite: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for item in composite.get("components") or []:
        name = str(item.get("name") or "").upper()
        if name:
            result[name] = item
    return result


def _strengths_and_weaknesses(
    components: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str]]:
    strengths: list[str] = []
    weaknesses: list[str] = []

    labels = {
        "VALUATION": "Wycena",
        "FINANCIAL_HEALTH": "Kondycja finansowa",
        "GROWTH": "Wzrost",
        "QUALITY": "Jakość",
    }

    for key in ("VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY"):
        item = components.get(key) or {}
        score = _num(item.get("normalized_score"))
        if score is None:
            continue
        label = labels[key]
        if score >= 65:
            strengths.append(f"{label}: mocny filar ({score:.1f}/100).")
        elif score < 45:
            weaknesses.append(f"{label}: słaby filar ({score:.1f}/100).")

    return strengths, weaknesses


def build_composite_decision_details(
    composite: dict[str, Any],
    *,
    priority_action: str,
    priority_reason: str,
    queue_action: str,
    market_context: dict[str, Any] | None = None,
    portfolio_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    components = _component_map(composite)
    strengths, weaknesses = _strengths_and_weaknesses(components)

    coverage = _num(composite.get("coverage_pct")) or 0.0
    confidence = _num(composite.get("confidence_pct")) or 0.0

    valuation_context = composite.get("valuation_context") or {}
    current_price = _num(valuation_context.get("current_price"))
    fair_value = _num(valuation_context.get("fair_value"))
    valuation_confidence_pct = _num(valuation_context.get("confidence_pct"))
    valuation_source = str(valuation_context.get("source") or "")

    recency_context = composite.get("recency_context") or {}
    freshness = evaluate_decision_freshness(
        quote_time=recency_context.get("quote_time"),
        fundamentals_updated_at=recency_context.get("fundamentals_updated_at"),
        fair_value_created_at=recency_context.get("fair_value_created_at") or valuation_context.get("created_at"),
    )
    trust_guard = evaluate_decision_trust_guard(
        freshness_status=freshness["decision_freshness_status"],
        freshness_summary=freshness["decision_freshness_summary"],
        freshness_recheck_required=freshness["decision_freshness_recheck_required"],
    )
    refresh_guidance = build_decision_refresh_guidance(
        freshness_sources=freshness["decision_freshness_sources"],
        trust_status=trust_guard["decision_trust_status"],
    )

    valuation_potential_pct = None
    if current_price is not None and current_price > 0 and fair_value is not None and fair_value > 0:
        valuation_potential_pct = round((fair_value / current_price - 1.0) * 100.0, 1)

    if valuation_potential_pct is None:
        valuation_signal = "UNKNOWN"
        valuation_label = "BRAK WYCENY"
        valuation_summary = "Brak pełnych danych ceny i Fair Value do oceny potencjału."
    elif valuation_potential_pct >= 20.0:
        valuation_signal = "UNDERVALUED"
        valuation_label = "NIEDOWARTOŚCIOWANA"
        valuation_summary = f"Fair Value wskazuje potencjał wzrostu około {valuation_potential_pct:.1f}% względem kursu."
    elif valuation_potential_pct <= -15.0:
        valuation_signal = "OVERVALUED"
        valuation_label = "PRZEWARTOŚCIOWANA"
        valuation_summary = f"Fair Value jest około {abs(valuation_potential_pct):.1f}% poniżej kursu rynkowego."
    else:
        valuation_signal = "FAIR"
        valuation_label = "NEUTRALNA"
        valuation_summary = f"Wycena jest relatywnie blisko rynku ({valuation_potential_pct:+.1f}%)."
    health_score = _num((components.get("FINANCIAL_HEALTH") or {}).get("normalized_score"))
    guard_input = {
        "coverage_pct": coverage,
        "confidence_pct": confidence,
        "financial_health_score": health_score,
    }
    guarded = apply_decision_pipeline_guard(
        guard_input,
        priority_action=str(priority_action or ""),
        queue_action=str(queue_action or ""),
        explicit_data_quality=True,
    )
    data_quality = {
        "data_quality_status": guarded["data_quality_status"],
        "data_quality_label": guarded["data_quality_label"],
        "data_quality_reason": guarded["data_quality_reason"],
        "decision_ready": guarded["decision_ready"],
    }
    guarded_priority_action = guarded["priority_action"]
    guarded_queue_action = guarded["queue_action"]

    conviction = calculate_decision_conviction(
        composite,
        priority_action=guarded_priority_action,
        queue_action=guarded_queue_action,
        data_quality_status=data_quality["data_quality_status"],
        decision_ready=data_quality["decision_ready"],
        valuation_potential_pct=valuation_potential_pct,
        hard_financial_risk=bool(guarded.get("hard_financial_risk")),
    )

    action_labels = {
        "TOP_PICK": "TOP PICK",
        "WATCH": "OBSERWUJ",
        "WAIT": "POCZEKAJ",
        "AVOID": "UNIKAJ",
    }
    queue_labels = {
        "ANALYZE_NOW": "ANALIZUJ TERAZ",
        "REVIEW": "PRZEJRZYJ",
        "MONITOR": "MONITORUJ",
        "SKIP": "POMIŃ",
    }
    final_reason = str(priority_reason or "")
    if guarded.get("guard_applied") and guarded.get("guard_reason"):
        final_reason = str(guarded["guard_reason"])

    decision_summary = {
        "TOP_PICK": "Mocny kandydat do dalszej analizy inwestycyjnej.",
        "WATCH": "Kandydat do obserwacji i dalszej analizy.",
        "WAIT": "Na obecnych danych lepiej poczekać na mocniejszy sygnał.",
        "AVOID": "Profil ryzyka nie uzasadnia obecnie dalszego priorytetu.",
    }.get(guarded_priority_action, "Wymagana dalsza analiza.")

    if guarded.get("hard_financial_risk"):
        risk_summary = "Krytycznie słaba kondycja finansowa jest głównym czynnikiem ryzyka."
    elif weaknesses:
        risk_summary = "Najważniejsze ryzyka: " + " ".join(weaknesses[:2])
    elif not data_quality["decision_ready"]:
        risk_summary = data_quality["data_quality_reason"]
    else:
        risk_summary = "Brak krytycznego sygnału ryzyka w dostępnych filarach Composite Rating."

    next_step = {
        "ANALYZE_NOW": "Przejdź do pełnej analizy spółki przed decyzją inwestycyjną.",
        "REVIEW": "Zweryfikuj słabsze filary i źródła danych przed podjęciem decyzji.",
        "MONITOR": "Monitoruj spółkę i uzupełnij dane przed ponowną oceną.",
        "SKIP": "Nie zwiększaj priorytetu bez wyraźnej poprawy profilu ryzyka lub danych.",
    }.get(guarded_queue_action, "Zweryfikuj dane przed podjęciem decyzji.")

    follow_up: list[str] = []
    if not data_quality["decision_ready"]:
        follow_up.append(data_quality["data_quality_reason"])
    if guarded.get("hard_financial_risk"):
        follow_up.append("Krytyczna kondycja finansowa wymaga analizy ryzyka przed jakąkolwiek decyzją.")
    if coverage < 100:
        follow_up.append("Uzupełnij brakujące dane, aby zwiększyć pokrycie Composite Rating.")
    if confidence < 75:
        follow_up.append("Zweryfikuj źródła danych i czynniki obniżające confidence.")
    if not strengths:
        follow_up.append("Brak wyraźnego mocnego filaru — wymagana dodatkowa analiza jakościowa.")
    if weaknesses:
        follow_up.append("Przeanalizuj słabe filary przed podjęciem decyzji inwestycyjnej.")



    evidence = build_decision_evidence_context(
        market=str(composite.get("market") or ""),
        ticker=str(composite.get("ticker") or ""),
        composite=composite,
        valuation={
            "score": _num((components.get("VALUATION") or {}).get("normalized_score")),
            "confidence_pct": _num((components.get("VALUATION") or {}).get("confidence_pct")),
            "reason": valuation_summary,
        },
        financial_health={
            "score": _num((components.get("FINANCIAL_HEALTH") or {}).get("normalized_score")),
            "confidence_pct": _num((components.get("FINANCIAL_HEALTH") or {}).get("confidence_pct")),
        },
        growth={
            "score": _num((components.get("GROWTH") or {}).get("normalized_score")),
            "confidence_pct": _num((components.get("GROWTH") or {}).get("confidence_pct")),
        },
        quality={
            "score": _num((components.get("QUALITY") or {}).get("normalized_score")),
            "confidence_pct": _num((components.get("QUALITY") or {}).get("confidence_pct")),
        },
        market_context=market_context,
        portfolio_context=portfolio_context,
    )
    evidence_payload = evidence.to_dict()

    decision_confidence = calculate_decision_confidence(
        coverage_pct=coverage,
        confidence_pct=confidence,
        data_quality_status=data_quality["data_quality_status"],
        decision_ready=data_quality["decision_ready"],
        conviction_agreement_pct=conviction["conviction_agreement_pct"],
        valuation_confidence_pct=valuation_confidence_pct,
        valuation_available=bool(current_price is not None and fair_value is not None),
        hard_financial_risk=bool(guarded.get("hard_financial_risk")),
        evidence_quality=evidence_payload["evidence_quality"],
    )
    decision_confidence = apply_fair_value_alignment(
        decision_confidence,
        valuation_signal=valuation_signal,
        valuation_confidence_pct=valuation_confidence_pct,
        priority_action=guarded_priority_action,
    )
    final_quality = evaluate_final_decision_quality(
        priority_action=guarded_priority_action,
        decision_confidence_score=decision_confidence["decision_confidence_score"],
        evidence_quality=evidence_payload["evidence_quality"],
        valuation_alignment=decision_confidence["decision_confidence_valuation_alignment"],
        valuation_confidence_pct=valuation_confidence_pct,
        decision_ready=data_quality["decision_ready"],
        hard_financial_risk=bool(guarded.get("hard_financial_risk")),
        weaknesses=weaknesses,
    )
    if final_quality["final_decision_quality_status"] in {"BLOCKED", "CONFLICTED", "CAUTION"}:
        recommendation = final_quality["final_decision_quality_recommendation"]
        if recommendation not in follow_up:
            follow_up.append(recommendation)

    explanation = build_decision_explanation(
        priority_action=guarded_priority_action,
        priority_label=action_labels.get(guarded_priority_action, guarded_priority_action),
        decision_summary=decision_summary,
        decision_confidence_score=decision_confidence["decision_confidence_score"],
        decision_confidence_label=decision_confidence["decision_confidence_label"],
        evidence_quality=evidence_payload["evidence_quality"],
        valuation_alignment=decision_confidence["decision_confidence_valuation_alignment"],
        valuation_summary=valuation_summary,
        final_quality_status=final_quality["final_decision_quality_status"],
        final_quality_summary=final_quality["final_decision_quality_summary"],
        positive_evidence=evidence_payload["positive_evidence"],
        negative_evidence=evidence_payload["negative_evidence"],
        contradictions=final_quality["final_decision_contradictions"],
        risk_flags=final_quality["final_decision_risk_flags"],
        strengths=strengths,
        weaknesses=weaknesses,
    )

    actionability = build_decision_actionability(
        priority_action=guarded_priority_action,
        decision_ready=data_quality["decision_ready"],
        decision_confidence_score=decision_confidence["decision_confidence_score"],
        evidence_quality=evidence_payload["evidence_quality"],
        valuation_alignment=decision_confidence["decision_confidence_valuation_alignment"],
        valuation_potential_pct=valuation_potential_pct,
        final_quality_status=final_quality["final_decision_quality_status"],
        final_quality_recommendation=final_quality["final_decision_quality_recommendation"],
        limiting_factors=decision_confidence["decision_confidence_limiting_factors"],
        missing_evidence=evidence_payload["missing_evidence"],
        contradictions=final_quality["final_decision_contradictions"],
        risk_flags=final_quality["final_decision_risk_flags"],
        follow_up=follow_up,
    )

    monitoring = build_decision_monitoring(
        decision_ready=data_quality["decision_ready"],
        decision_confidence_score=decision_confidence["decision_confidence_score"],
        evidence_quality=evidence_payload["evidence_quality"],
        valuation_alignment=decision_confidence["decision_confidence_valuation_alignment"],
        final_quality_status=final_quality["final_decision_quality_status"],
        actionability_status=actionability["decision_actionability_status"],
        upgrade_triggers=actionability["decision_upgrade_triggers"],
        downgrade_triggers=actionability["decision_downgrade_triggers"],
        watch_for=actionability["decision_watch_for"],
        hard_financial_risk=bool(guarded.get("hard_financial_risk")),
    )

    decision_snapshot = build_decision_snapshot(
        priority_action=guarded_priority_action,
        decision_confidence_score=decision_confidence["decision_confidence_score"],
        evidence_quality=evidence_payload["evidence_quality"],
        valuation_alignment=decision_confidence["decision_confidence_valuation_alignment"],
        final_quality_status=final_quality["final_decision_quality_status"],
        monitoring_status=monitoring["decision_monitoring_status"],
        monitoring_urgency=monitoring["decision_monitoring_urgency"],
        decision_ready=data_quality["decision_ready"],
        hard_financial_risk=bool(guarded.get("hard_financial_risk")),
    )
    decision_change = compare_decision_snapshots(None, decision_snapshot)

    diagnostics = composite.get("diagnostics") or []
    for item in diagnostics:
        if not item.get("available", True):
            action = str(item.get("action") or "").strip()
            if action and action not in follow_up:
                follow_up.append(action)

    return {
        "market": str(composite.get("market") or "").upper(),
        "ticker": str(composite.get("ticker") or "").upper(),
        "score": _num(composite.get("score")),
        "rating": str(composite.get("rating") or "INCOMPLETE"),
        "coverage_pct": coverage,
        "confidence_pct": confidence,
        "data_quality_status": data_quality["data_quality_status"],
        "data_quality_label": data_quality["data_quality_label"],
        "data_quality_reason": data_quality["data_quality_reason"],
        "decision_ready": data_quality["decision_ready"],
        "hard_financial_risk": bool(guarded.get("hard_financial_risk")),
        "decision_freshness_status": freshness["decision_freshness_status"],
        "decision_freshness_label": freshness["decision_freshness_label"],
        "decision_freshness_summary": freshness["decision_freshness_summary"],
        "decision_freshness_recheck_required": freshness["decision_freshness_recheck_required"],
        "decision_freshness_sources": freshness["decision_freshness_sources"],
        "decision_trust_status": trust_guard["decision_trust_status"],
        "decision_trust_label": trust_guard["decision_trust_label"],
        "decision_trust_summary": trust_guard["decision_trust_summary"],
        "decision_trusted_for_action": trust_guard["decision_trusted_for_action"],
        "decision_trust_action": trust_guard["decision_trust_action"],
        "decision_trust_reasons": trust_guard["decision_trust_reasons"],
        "decision_refresh_status": refresh_guidance["decision_refresh_status"],
        "decision_refresh_label": refresh_guidance["decision_refresh_label"],
        "decision_refresh_summary": refresh_guidance["decision_refresh_summary"],
        "decision_refresh_actions": refresh_guidance["decision_refresh_actions"],
        "decision_refresh_recheck_after_updates": refresh_guidance["decision_refresh_recheck_after_updates"],
        "available_components": int(composite.get("available_components") or 0),
        "total_components": int(composite.get("total_components") or 4),
        "priority_action": guarded_priority_action,
        "priority_label": action_labels.get(guarded_priority_action, guarded_priority_action),
        "priority_reason": final_reason,
        "queue_action": guarded_queue_action,
        "queue_label": queue_labels.get(guarded_queue_action, guarded_queue_action),
        "decision_summary": decision_summary,
        "decision_reason": final_reason,
        "risk_summary": risk_summary,
        "next_step": next_step,
        "current_price": current_price,
        "fair_value": fair_value,
        "valuation_potential_pct": valuation_potential_pct,
        "valuation_confidence_pct": valuation_confidence_pct,
        "valuation_source": valuation_source,
        "valuation_signal": valuation_signal,
        "valuation_label": valuation_label,
        "valuation_summary": valuation_summary,
        "conviction_score": conviction["conviction_score"],
        "conviction_level": conviction["conviction_level"],
        "conviction_label": conviction["conviction_label"],
        "conviction_summary": conviction["conviction_summary"],
        "conviction_agreement_pct": conviction["conviction_agreement_pct"],
        "conviction_valuation_support": conviction["conviction_valuation_support"],
        "conviction_limiting_factors": conviction["conviction_limiting_factors"],
        "decision_confidence_score": decision_confidence["decision_confidence_score"],
        "decision_confidence_level": decision_confidence["decision_confidence_level"],
        "decision_confidence_label": decision_confidence["decision_confidence_label"],
        "decision_confidence_summary": decision_confidence["decision_confidence_summary"],
        "decision_confidence_limiting_factors": decision_confidence["decision_confidence_limiting_factors"],
        "decision_confidence_valuation_alignment": decision_confidence["decision_confidence_valuation_alignment"],
        "final_decision_quality_status": final_quality["final_decision_quality_status"],
        "final_decision_quality_label": final_quality["final_decision_quality_label"],
        "final_decision_quality_summary": final_quality["final_decision_quality_summary"],
        "final_decision_contradictions": final_quality["final_decision_contradictions"],
        "final_decision_risk_flags": final_quality["final_decision_risk_flags"],
        "final_decision_quality_recommendation": final_quality["final_decision_quality_recommendation"],
        "decision_explanation_headline": explanation["decision_explanation_headline"],
        "decision_explanation_summary": explanation["decision_explanation_summary"],
        "decision_explanation_pros": explanation["decision_explanation_pros"],
        "decision_explanation_risks": explanation["decision_explanation_risks"],
        "decision_explanation_fair_value": explanation["decision_explanation_fair_value"],
        "decision_explanation_confidence": explanation["decision_explanation_confidence"],
        "decision_explanation_quality_status": explanation["decision_explanation_quality_status"],
        "decision_explanation_action": explanation["decision_explanation_action"],
        "decision_actionability_status": actionability["decision_actionability_status"],
        "decision_actionability_summary": actionability["decision_actionability_summary"],
        "decision_next_action": actionability["decision_next_action"],
        "decision_watch_for": actionability["decision_watch_for"],
        "decision_upgrade_triggers": actionability["decision_upgrade_triggers"],
        "decision_downgrade_triggers": actionability["decision_downgrade_triggers"],
        "decision_actionability_action": actionability["decision_actionability_action"],
        "decision_monitoring_status": monitoring["decision_monitoring_status"],
        "decision_monitoring_urgency": monitoring["decision_monitoring_urgency"],
        "decision_monitoring_summary": monitoring["decision_monitoring_summary"],
        "decision_change_triggers": monitoring["decision_change_triggers"],
        "decision_recheck_required": monitoring["decision_recheck_required"],
        "decision_snapshot_version": decision_snapshot["decision_snapshot_version"],
        "decision_snapshot_fingerprint": decision_snapshot["decision_snapshot_fingerprint"],
        "decision_change_status": decision_change["decision_change_status"],
        "decision_change_summary": decision_change["decision_change_summary"],
        "decision_changed": decision_change["decision_changed"],
        "decision_changes": decision_change["decision_changes"],
        "evidence_quality": evidence_payload["evidence_quality"],
        "positive_evidence": list(evidence_payload["positive_evidence"]),
        "negative_evidence": list(evidence_payload["negative_evidence"]),
        "neutral_evidence": list(evidence_payload["neutral_evidence"]),
        "missing_evidence": list(evidence_payload["missing_evidence"]),
        "portfolio_constraint": evidence_payload["portfolio_constraint"],
        "portfolio_constraint_reason": evidence_payload["portfolio_constraint_reason"],
        "market_state": evidence_payload["market_state"],
        "market_breadth_state": evidence_payload["market_breadth_state"],
        "components": [
            {
                "name": key,
                "score": _num((components.get(key) or {}).get("normalized_score")),
                "confidence_pct": _num((components.get(key) or {}).get("confidence_pct")),
                "available": bool((components.get(key) or {}).get("available", False)),
            }
            for key in ("VALUATION", "FINANCIAL_HEALTH", "GROWTH", "QUALITY")
        ],
        "strengths": strengths,
        "weaknesses": weaknesses,
        "follow_up": follow_up,
        "diagnostics": diagnostics,
        "automatic_trading": False,
    }
