from __future__ import annotations
from typing import Any

def _num(value: Any) -> float:
    try: return float(value)
    except (TypeError, ValueError): return 0.0

def composite_data_quality(row: dict[str, Any]) -> dict[str, Any]:
    """Describe evidence quality independently from the investment score."""
    coverage=max(0.0,min(100.0,_num(row.get("coverage_pct"))))
    confidence=max(0.0,min(100.0,_num(row.get("confidence_pct"))))
    if coverage < 50.0 or confidence < 45.0:
        status="INSUFFICIENT"; label="NIEWYSTARCZAJĄCE"
        reason="Za mało wiarygodnych danych do pełnej oceny inwestycyjnej."
    elif coverage < 75.0 or confidence < 55.0:
        status="LOW"; label="NISKA"
        reason="Wynik jest wstępny — część danych lub pewność modelu pozostaje ograniczona."
    elif coverage < 90.0 or confidence < 70.0:
        status="MEDIUM"; label="ŚREDNIA"
        reason="Dane wystarczają do oceny, ale wynik wymaga zachowania umiarkowanej ostrożności."
    else:
        status="HIGH"; label="WYSOKA"
        reason="Pokrycie i pewność danych są wysokie."
    return {"data_quality_status":status,"data_quality_label":label,"data_quality_reason":reason,"decision_ready":status in {"MEDIUM","HIGH"}}
