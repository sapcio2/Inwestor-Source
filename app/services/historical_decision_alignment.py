from __future__ import annotations

from typing import Any

POSITIVE_ACTIONS = {"BUY", "ACCUMULATE", "ADD", "INCREASE"}
DEFENSIVE_ACTIONS = {"AVOID", "SELL", "REDUCE", "EXIT"}
OBSERVATION_ACTIONS = {"WATCH", "WAIT", "HOLD", "MONITOR", "REVIEW"}


def _norm(value: Any) -> str:
    return str(value or "").strip().upper()


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def build_historical_decision_alignment(
    decision_details: dict[str, Any] | None,
    historical_context: dict[str, Any] | None,
) -> dict[str, Any]:
    decision = dict(decision_details or {})
    history = dict(historical_context or {})

    action = _norm(
        decision.get("priority_action")
        or decision.get("action")
        or decision.get("decision")
    )

    base = {
        "status": "UNAVAILABLE",
        "alignment": "UNAVAILABLE",
        "label": "BRAK DANYCH",
        "current_action": action,
        "informational_only": True,
        "affects_decision": False,
        "affects_confidence": False,
        "affects_evidence_quality": False,
        "summary": "Brak wystarczających danych do porównania decyzji z historią.",
        "reasons": [],
    }

    if history.get("status") != "OK" or not action:
        return base

    potential = _norm(history.get("potential_level"))
    risk = _norm(history.get("risk_level"))
    repeatability = _norm(history.get("repeatability_level"))
    p10 = _number(history.get("p10_pct"))
    median = _number(history.get("median_pct"))
    drawdown = _number(history.get("worst_drawdown_pct"))

    severe_risk = (
        risk == "VERY_HIGH"
        or (drawdown is not None and drawdown <= -55.0)
        or (p10 is not None and p10 <= -30.0)
    )
    elevated_risk = (
        risk in {"HIGH", "VERY_HIGH"}
        or (drawdown is not None and drawdown <= -40.0)
        or (p10 is not None and p10 <= -20.0)
    )
    strong_history = (
        potential in {"HIGH", "VERY_HIGH"}
        and repeatability == "HIGH"
        and median is not None
        and median >= 15.0
    )
    weak_history = potential in {"LOW", "MODERATE"} and elevated_risk

    reasons: list[str] = []

    if action in DEFENSIVE_ACTIONS:
        if elevated_risk:
            alignment = "SUPPORTS"
            reasons.append(
                "Historyczny profil ryzyka jest zgodny z ostrożnym charakterem bieżącej decyzji."
            )
            if strong_history:
                reasons.append(
                    "Historia pokazuje też wysoki potencjał, więc zgodność dotyczy przede wszystkim ryzyka."
                )
        elif strong_history and not severe_risk:
            alignment = "WARNS"
            reasons.append(
                "Historia pokazuje wysoki i powtarzalny potencjał przy braku skrajnego ryzyka."
            )
        else:
            alignment = "NEUTRAL"
            reasons.append("Historia nie daje jednoznacznego argumentu dla decyzji defensywnej.")

    elif action in POSITIVE_ACTIONS:
        if severe_risk:
            alignment = "WARNS"
            reasons.append(
                "Bardzo wysokie ryzyko historyczne ogranicza wsparcie dla pozytywnej decyzji."
            )
        elif strong_history and not elevated_risk:
            alignment = "SUPPORTS"
            reasons.append(
                "Wysoki historyczny potencjał i powtarzalność są spójne z pozytywnym kierunkiem decyzji."
            )
        elif weak_history:
            alignment = "WARNS"
            reasons.append(
                "Historyczny potencjał jest ograniczony względem poziomu ryzyka."
            )
        else:
            alignment = "NEUTRAL"
            reasons.append("Historia nie daje jednoznacznego wsparcia ani ostrzeżenia.")

    elif action in OBSERVATION_ACTIONS:
        if weak_history or (severe_risk and potential not in {"HIGH", "VERY_HIGH"}):
            alignment = "WARNS"
            reasons.append(
                "Historia uzasadnia dodatkową ostrożność przy obserwacyjnej decyzji."
            )
        elif strong_history and risk in {"LOW", "MODERATE"}:
            alignment = "SUPPORTS"
            reasons.append(
                "Historia pokazuje korzystny i stosunkowo stabilny profil dla decyzji obserwacyjnej."
            )
        else:
            alignment = "NEUTRAL"
            reasons.append(
                "Historia zawiera jednocześnie argumenty pozytywne i ryzyka, więc nie daje jednoznacznego kierunku."
            )
    else:
        alignment = "NEUTRAL"
        reasons.append(
            "Bieżący typ decyzji nie ma specjalnej reguły historycznej; kontekst pozostaje neutralny."
        )

    labels = {"SUPPORTS": "WSPIERA", "NEUTRAL": "NEUTRALNA", "WARNS": "OSTRZEGA"}
    profile = str(history.get("profile") or "").strip()

    if alignment == "SUPPORTS":
        summary = f"Historia wspiera charakter bieżącej decyzji {action}."
    elif alignment == "WARNS":
        summary = f"Historia wskazuje na czynnik ostrożności wobec decyzji {action}."
    else:
        summary = (
            f"Historia jest neutralna wobec decyzji {action}; nie daje "
            "jednoznacznego argumentu za zmianą jej charakteru."
        )

    if profile:
        summary += f" Profil: {profile}."

    return {
        **base,
        "status": "OK",
        "alignment": alignment,
        "label": labels[alignment],
        "summary": summary,
        "reasons": reasons,
        "potential_level": potential,
        "risk_level": risk,
        "repeatability_level": repeatability,
        "median_pct": median,
        "p10_pct": p10,
        "worst_drawdown_pct": drawdown,
    }
