from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
import json
import sqlite3
from typing import Any


@dataclass
class DecisionOutcome:
    decision_id: int
    ticker: str
    company_name: str
    action: str
    status: str
    created_at: str
    age_days: int
    entry_price: float
    current_price: float
    result_pct: float
    engine_score: int
    confidence: int
    signal: str
    weight_pct: float
    horizon_7_pct: float | None
    horizon_30_pct: float | None
    horizon_90_pct: float | None
    error_tags: list[str]


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _parse_date(value: str) -> date:
    return datetime.fromisoformat(value).date()


def _decision_rows(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT d.*,
               q.price AS current_price,
               q.quote_time,
               COALESCE(v.margin_of_safety_pct,0) AS valuation_margin,
               COALESCE(v.confidence,0) AS valuation_confidence
        FROM investor_decisions d
        LEFT JOIN quotes q ON q.ticker=d.ticker
        LEFT JOIN valuation_snapshots v ON v.id=(
            SELECT vv.id
            FROM valuation_snapshots vv
            WHERE vv.ticker=d.ticker
              AND vv.created_at<=d.created_at
            ORDER BY vv.created_at DESC,vv.id DESC
            LIMIT 1
        )
        ORDER BY d.created_at,d.id
        """
    ).fetchall()


def _historical_price(
    connection: sqlite3.Connection,
    ticker: str,
    target_date: date,
) -> float | None:
    try:
        row = connection.execute(
            """
            SELECT close_price
            FROM price_history
            WHERE ticker=?
              AND price_date<=?
            ORDER BY price_date DESC
            LIMIT 1
            """,
            (ticker, target_date.isoformat()),
        ).fetchone()
        if row:
            value = _float(row["close_price"])
            return value if value > 0 else None
    except sqlite3.OperationalError:
        pass
    return None


def _return_for_action(action: str, entry: float, exit_price: float) -> float | None:
    if entry <= 0 or exit_price <= 0:
        return None
    if action in {"SPRZEDAJ", "REDUKUJ"}:
        return (entry / exit_price - 1) * 100
    return (exit_price / entry - 1) * 100


def _signal_from_reason(reason: str, note: str) -> str:
    text = f"{reason} {note}".upper()
    for signal in ("KUP 3", "KUP 2", "KUP 1", "BLISKO ZAKUPU"):
        if signal in text:
            return signal
    return "BRAK"


def _error_tags(
    *,
    action: str,
    result_pct: float,
    score: int,
    confidence: int,
    weight_pct: float,
    valuation_margin: float,
    valuation_confidence: int,
    stop_price: float,
    current_price: float,
    age_days: int,
) -> list[str]:
    tags: list[str] = []

    if confidence < 55:
        tags.append("DECYZJA PRZY NIEPEŁNYCH DANYCH")
    if weight_pct > 15:
        tags.append("ZA DUŻA KONCENTRACJA")
    if action == "KUP" and valuation_confidence >= 40 and valuation_margin < -10:
        tags.append("ZAKUP POWYŻEJ WARTOŚCI GODZIWEJ")
    if action == "KUP" and score < 60:
        tags.append("ZAKUP PRZY NISKIEJ OCENIE SILNIKA")
    if action in {"SPRZEDAJ", "REDUKUJ"} and result_pct < -5:
        tags.append("POTENCJALNIE ZBYT WCZESNA SPRZEDAŻ")
    if stop_price > 0 and current_price > 0 and current_price < stop_price:
        tags.append("NARUSZONY STOP-LOSS")
    if age_days < 7 and action in {"SPRZEDAJ", "REDUKUJ"}:
        tags.append("BARDZO KRÓTKI HORYZONT")
    if result_pct <= -10:
        tags.append("STRATA POWYŻEJ 10%")

    return tags


def analyze_decisions(connection: sqlite3.Connection) -> list[DecisionOutcome]:
    rows = _decision_rows(connection)
    results: list[DecisionOutcome] = []

    for row in rows:
        try:
            created = _parse_date(row["created_at"])
        except Exception:
            continue

        age_days = (date.today() - created).days
        entry_price = _float(row["execution_price"]) or _float(row["planned_price"])
        current_price = _float(row["current_price"])
        result_pct = _return_for_action(
            row["action"],
            entry_price,
            current_price,
        )
        result_pct = result_pct if result_pct is not None else 0.0

        horizons = {}
        for days in (7, 30, 90):
            target = created + timedelta(days=days)
            if target > date.today():
                horizons[days] = None
                continue
            price = _historical_price(connection, row["ticker"], target)
            horizons[days] = (
                _return_for_action(row["action"], entry_price, price)
                if price is not None
                else None
            )

        signal = _signal_from_reason(row["reason"], row["note"])
        weight_pct = 0.0
        try:
            analysis = json.loads(row["note"]) if str(row["note"]).strip().startswith("{") else {}
            weight_pct = _float(analysis.get("weight_pct"))
        except Exception:
            pass

        tags = _error_tags(
            action=row["action"],
            result_pct=result_pct,
            score=int(row["engine_score"]),
            confidence=int(row["confidence"]),
            weight_pct=weight_pct,
            valuation_margin=_float(row["valuation_margin"]),
            valuation_confidence=int(row["valuation_confidence"]),
            stop_price=_float(row["stop_price"]),
            current_price=current_price,
            age_days=age_days,
        )

        results.append(
            DecisionOutcome(
                decision_id=int(row["id"]),
                ticker=row["ticker"],
                company_name=row["company_name"],
                action=row["action"],
                status=row["status"],
                created_at=row["created_at"],
                age_days=age_days,
                entry_price=entry_price,
                current_price=current_price,
                result_pct=result_pct,
                engine_score=int(row["engine_score"]),
                confidence=int(row["confidence"]),
                signal=signal,
                weight_pct=weight_pct,
                horizon_7_pct=horizons[7],
                horizon_30_pct=horizons[30],
                horizon_90_pct=horizons[90],
                error_tags=tags,
            )
        )

    return results


def _stats(values: list[float]) -> dict[str, float]:
    if not values:
        return {
            "count": 0,
            "average": 0.0,
            "median": 0.0,
            "success_rate": 0.0,
        }
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        median = ordered[middle]
    else:
        median = (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "count": len(values),
        "average": sum(values) / len(values),
        "median": median,
        "success_rate": sum(value > 0 for value in values) / len(values) * 100,
    }


def _group_by(
    outcomes: list[DecisionOutcome],
    key_function,
    value_field: str = "result_pct",
) -> list[dict[str, Any]]:
    groups: dict[str, list[float]] = {}
    for outcome in outcomes:
        key = str(key_function(outcome))
        value = getattr(outcome, value_field)
        if value is None:
            continue
        groups.setdefault(key, []).append(float(value))

    rows = []
    for key, values in groups.items():
        row = {"group": key}
        row.update(_stats(values))
        rows.append(row)
    rows.sort(key=lambda item: (item["average"], item["count"]), reverse=True)
    return rows


def strategy_report(connection: sqlite3.Connection) -> dict[str, Any]:
    outcomes = analyze_decisions(connection)

    current_results = [
        outcome.result_pct
        for outcome in outcomes
        if outcome.entry_price > 0 and outcome.current_price > 0
    ]

    horizon_stats = {}
    for days, field in (
        (7, "horizon_7_pct"),
        (30, "horizon_30_pct"),
        (90, "horizon_90_pct"),
    ):
        values = [
            getattr(outcome, field)
            for outcome in outcomes
            if getattr(outcome, field) is not None
        ]
        horizon_stats[str(days)] = _stats([float(value) for value in values])

    score_buckets = _group_by(
        outcomes,
        lambda item: (
            "80+" if item.engine_score >= 80
            else "70–79" if item.engine_score >= 70
            else "60–69" if item.engine_score >= 60
            else "<60"
        ),
    )

    signal_stats = _group_by(outcomes, lambda item: item.signal)
    action_stats = _group_by(outcomes, lambda item: item.action)

    error_counter: dict[str, list[float]] = {}
    for outcome in outcomes:
        for tag in outcome.error_tags:
            error_counter.setdefault(tag, []).append(outcome.result_pct)

    errors = []
    for tag, values in error_counter.items():
        row = {"error": tag}
        row.update(_stats(values))
        errors.append(row)
    errors.sort(key=lambda item: (item["count"], -item["average"]), reverse=True)

    best = sorted(outcomes, key=lambda item: item.result_pct, reverse=True)[:10]
    worst = sorted(outcomes, key=lambda item: item.result_pct)[:10]

    insights: list[str] = []

    high_score = next((row for row in score_buckets if row["group"] == "80+"), None)
    low_score = next((row for row in score_buckets if row["group"] == "<60"), None)
    if high_score and high_score["count"] >= 2:
        insights.append(
            f"Decyzje z oceną 80+ mają średni wynik "
            f"{high_score['average']:+.2f}% i skuteczność "
            f"{high_score['success_rate']:.1f}%."
        )
    if low_score and low_score["count"] >= 2:
        insights.append(
            f"Decyzje z oceną poniżej 60 mają średni wynik "
            f"{low_score['average']:+.2f}%."
        )

    strongest_signal = next(
        (row for row in signal_stats if row["group"] != "BRAK" and row["count"] >= 2),
        None,
    )
    if strongest_signal:
        insights.append(
            f"Najlepszy sygnał z wystarczającą historią: "
            f"{strongest_signal['group']} "
            f"({strongest_signal['average']:+.2f}%)."
        )

    if errors:
        top_error = errors[0]
        insights.append(
            f"Najczęściej wykrywany błąd: {top_error['error']} "
            f"({top_error['count']} przypadków)."
        )

    if not insights:
        insights.append(
            "Historia jest jeszcze zbyt krótka. Zapisuj i aktualizuj decyzje, "
            "aby raport zaczął wykrywać trwałe wzorce."
        )

    return {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "decision_count": len(outcomes),
        "current": _stats(current_results),
        "horizons": horizon_stats,
        "score_buckets": score_buckets,
        "signal_stats": signal_stats,
        "action_stats": action_stats,
        "errors": errors,
        "best": [asdict(item) for item in best],
        "worst": [asdict(item) for item in worst],
        "outcomes": [asdict(item) for item in outcomes],
        "insights": insights,
    }


def save_strategy_report(
    connection: sqlite3.Connection,
    report: dict[str, Any],
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO strategy_reports(
            created_at,decision_count,average_return,success_rate,
            report_json
        ) VALUES(?,?,?,?,?)
        """,
        (
            report["created_at"],
            report["decision_count"],
            report["current"]["average"],
            report["current"]["success_rate"],
            json.dumps(report, ensure_ascii=False),
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def report_history(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT id,created_at,decision_count,average_return,success_rate
        FROM strategy_reports
        ORDER BY created_at DESC,id DESC
        LIMIT 100
        """
    ).fetchall()


def create_manual_error(
    connection: sqlite3.Connection,
    *,
    decision_id: int | None,
    ticker: str,
    error_type: str,
    severity: int,
    description: str,
    corrective_rule: str,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO investor_errors(
            created_at,decision_id,ticker,error_type,severity,
            description,corrective_rule,status
        ) VALUES(?,?,?,?,?,?,?,'AKTYWNY')
        """,
        (
            datetime.now().isoformat(timespec="seconds"),
            decision_id,
            ticker,
            error_type,
            severity,
            description,
            corrective_rule,
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def list_manual_errors(connection: sqlite3.Connection):
    return connection.execute(
        """
        SELECT *
        FROM investor_errors
        ORDER BY
            CASE status WHEN 'AKTYWNY' THEN 0 ELSE 1 END,
            severity DESC,
            created_at DESC
        """
    ).fetchall()


def update_error_status(
    connection: sqlite3.Connection,
    error_id: int,
    status: str,
) -> None:
    if status not in {"AKTYWNY", "ROZWIĄZANY", "IGNOROWANY"}:
        raise ValueError("Nieprawidłowy status błędu.")
    connection.execute(
        "UPDATE investor_errors SET status=? WHERE id=?",
        (status, error_id),
    )
    connection.commit()
