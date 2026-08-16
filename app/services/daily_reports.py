from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
import csv
import html
import sqlite3
from typing import Any

from app.config import REPORTS_DIR
from app.portfolio.positions import valued_positions
from app.services.risk import analyze as analyze_risk


def _fmt_money(value: float) -> str:
    return f"{value:,.2f} zł"


def _safe(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _latest_purchase_plan(
    connection: sqlite3.Connection,
    user_id: int | None = None,
):
    if user_id is None:
        return connection.execute(
            """
            SELECT created_at,available_cash,reserve_pct,max_position_pct,plan_json
            FROM purchase_plans
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='purchase_plan_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return None

    return connection.execute(
        """
        SELECT p.created_at,p.available_cash,p.reserve_pct,
               p.max_position_pct,p.plan_json
        FROM purchase_plans p
        JOIN purchase_plan_owners o
          ON o.purchase_plan_id=p.id
         AND o.user_id=?
        ORDER BY p.id DESC
        LIMIT 1
        """,
        (int(user_id),),
    ).fetchone()


def build_daily_report(
    connection: sqlite3.Connection,
    user_id: int | None = None,
) -> dict[str, Any]:
    now = datetime.now()
    positions = valued_positions(connection, user_id=user_id)
    total_value = sum(_safe(row["value_pln"]) for row in positions)
    total_gain = sum(_safe(row["unrealized_pln"]) for row in positions)

    by_account: dict[str, float] = {}
    for row in positions:
        by_account[row["account_type"]] = (
            by_account.get(row["account_type"], 0.0) + _safe(row["value_pln"])
        )

    positions_sorted = sorted(
        positions,
        key=lambda row: _safe(row["value_pln"]),
        reverse=True,
    )

    if user_id is None:
        active_alerts = connection.execute(
            """
            SELECT priority,ticker,company_name,category,title,reason,status,last_seen
            FROM alerts
            WHERE status IN ('NOWY','POTWIERDZONY')
            ORDER BY priority,last_seen DESC
            LIMIT 50
            """
        ).fetchall()
    else:
        active_alerts = connection.execute(
            """
            SELECT a.priority,a.ticker,a.company_name,a.category,a.title,a.reason,a.status,a.last_seen
            FROM alerts a
            JOIN alert_owners o ON o.alert_id=a.id AND o.user_id=?
            WHERE a.status IN ('NOWY','POTWIERDZONY')
            ORDER BY a.priority,a.last_seen DESC
            LIMIT 50
            """,
            (int(user_id),),
        ).fetchall()

    scanner_top = connection.execute(
        """
        SELECT ticker,name,market,price,score,scan_signal,trend,rsi,
               support,resistance,scan_time
        FROM scanner_results
        ORDER BY score DESC,ticker
        LIMIT 15
        """
    ).fetchall()

    combined_top = connection.execute(
        """
        SELECT c.ticker,c.name,c.market,c.technical_score,
               c.fundamental_score,c.combined_score,c.combined_rating,
               c.updated_at
        FROM combined_scores c
        ORDER BY c.combined_score DESC,c.ticker
        LIMIT 15
        """
    ).fetchall()

    if user_id is None:
        upcoming = connection.execute(
            """
            SELECT ticker,company_name,event_type,event_date,status,notes
            FROM calendar_events
            WHERE event_date BETWEEN ? AND ?
              AND status NOT IN ('ZREALIZOWANE','ANULOWANE')
            ORDER BY event_date,ticker
            LIMIT 30
            """,
            (
                date.today().isoformat(),
                (date.today() + timedelta(days=30)).isoformat(),
            ),
        ).fetchall()
    else:
        upcoming = connection.execute(
            """
            SELECT e.ticker,e.company_name,e.event_type,e.event_date,e.status,e.notes
            FROM calendar_events e
            JOIN calendar_event_owners o ON o.calendar_event_id=e.id AND o.user_id=?
            WHERE e.event_date BETWEEN ? AND ?
              AND e.status NOT IN ('ZREALIZOWANE','ANULOWANE')
            ORDER BY e.event_date,e.ticker
            LIMIT 30
            """,
            (
                int(user_id),
                date.today().isoformat(),
                (date.today() + timedelta(days=30)).isoformat(),
            ),
        ).fetchall()

    if user_id is None:
        dividends = connection.execute(
            """
            SELECT currency,
                   SUM(CASE WHEN operation_type='Dividend' THEN amount ELSE 0 END) gross,
                   SUM(CASE WHEN operation_type='Withholding tax' THEN amount ELSE 0 END) tax
            FROM cash_operations
            WHERE operation_type IN ('Dividend','Withholding tax')
            GROUP BY currency
            """
        ).fetchall()
    else:
        dividends = connection.execute(
            """
            SELECT c.currency,
                   SUM(CASE WHEN c.operation_type='Dividend' THEN c.amount ELSE 0 END) gross,
                   SUM(CASE WHEN c.operation_type='Withholding tax' THEN c.amount ELSE 0 END) tax
            FROM cash_operations c
            JOIN cash_operation_owners o ON o.cash_operation_id=c.id AND o.user_id=?
            WHERE c.operation_type IN ('Dividend','Withholding tax')
            GROUP BY c.currency
            """,
            (int(user_id),),
        ).fetchall()

    latest_plan = _latest_purchase_plan(
        connection,
        user_id=user_id,
    )

    if user_id is None:
        risk = analyze_risk(connection)
    else:
        values = sorted((_safe(row["value_pln"]) for row in positions), reverse=True)
        scoped_total = sum(values)
        top3 = sum(values[:3]) / scoped_total * 100.0 if scoped_total > 0 else 0.0
        top5 = sum(values[:5]) / scoped_total * 100.0 if scoped_total > 0 else 0.0
        warnings = []
        score = 100
        if top3 > 60:
            score -= 30
            warnings.append("Wysoka koncentracja TOP 3.")
        elif top3 > 45:
            score -= 15
            warnings.append("Podwyższona koncentracja TOP 3.")
        if len(values) < 5 and scoped_total > 0:
            score -= 10
            warnings.append("Mała liczba pozycji w portfelu.")
        risk = {
            "score": max(0, min(100, score)),
            "top3": top3,
            "top5": top5,
            "warnings": warnings,
        }

    recommendations: list[str] = []
    critical = [row for row in active_alerts if int(row["priority"]) <= 2]
    if critical:
        recommendations.append(
            f"Najpierw zweryfikuj {len(critical)} alertów priorytetu 1–2."
        )
    if risk["top3"] > 45:
        recommendations.append(
            f"TOP 3 stanowi {risk['top3']:.1f}% portfela — ogranicz koncentrację."
        )
    if risk["score"] < 70:
        recommendations.append(
            f"Ocena dywersyfikacji wynosi {risk['score']}/100 — sprawdź strukturę."
        )
    high_score = [row for row in combined_top if _safe(row["combined_score"]) >= 80]
    if high_score:
        names = ", ".join(row["ticker"] for row in high_score[:5])
        recommendations.append(
            f"Najwyższe oceny łączne mają: {names}."
        )
    events_week = []
    today = date.today()
    for row in upcoming:
        event_day = datetime.strptime(row["event_date"], "%Y-%m-%d").date()
        if (event_day - today).days <= 7:
            events_week.append(row)
    if events_week:
        recommendations.append(
            f"W ciągu 7 dni zaplanowano {len(events_week)} wydarzeń korporacyjnych."
        )
    if not recommendations:
        recommendations.append("Brak istotnych ostrzeżeń mechanicznych.")

    return {
        "generated_at": now.isoformat(timespec="seconds"),
        "report_date": now.date().isoformat(),
        "portfolio": {
            "total_value": total_value,
            "total_gain": total_gain,
            "return_pct": (
                total_gain / (total_value - total_gain) * 100
                if total_value - total_gain > 0 else 0.0
            ),
            "position_count": len(positions_sorted),
            "by_account": by_account,
            "positions": [dict(row) for row in positions_sorted],
        },
        "risk": {
            "score": risk["score"],
            "top3_pct": risk["top3"],
            "top5_pct": risk["top5"],
            "warnings": risk["warnings"],
        },
        "alerts": [dict(row) for row in active_alerts],
        "scanner_top": [dict(row) for row in scanner_top],
        "combined_top": [dict(row) for row in combined_top],
        "upcoming_events": [dict(row) for row in upcoming],
        "dividends": [dict(row) for row in dividends],
        "latest_plan": dict(latest_plan) if latest_plan else None,
        "recommendations": recommendations,
    }


def save_report_snapshot(
    connection: sqlite3.Connection,
    report: dict[str, Any],
    html_path: str = "",
    text_path: str = "",
    user_id: int | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO generated_reports(
            created_at,report_date,total_value_pln,total_gain_pln,
            risk_score,active_alerts,upcoming_events,html_path,text_path
        ) VALUES(?,?,?,?,?,?,?,?,?)
        """,
        (
            report["generated_at"],
            report["report_date"],
            report["portfolio"]["total_value"],
            report["portfolio"]["total_gain"],
            report["risk"]["score"],
            len(report["alerts"]),
            len(report["upcoming_events"]),
            html_path,
            text_path,
        ),
    )
    report_id = int(cursor.lastrowid)
    if user_id is not None:
        owner_table = connection.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type='table' AND name='generated_report_owners' LIMIT 1"
        ).fetchone()
        if owner_table is not None:
            connection.execute(
                "INSERT OR REPLACE INTO generated_report_owners("
                "generated_report_id,user_id) VALUES(?,?)",
                (report_id, int(user_id)),
            )
    connection.commit()
    return report_id


def generated_report_history(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    limit: int = 200,
):
    safe_limit = max(1, min(500, int(limit or 200)))
    if user_id is None:
        return connection.execute(
            "SELECT id,created_at,total_value_pln,total_gain_pln,"
            "risk_score,active_alerts,upcoming_events "
            "FROM generated_reports "
            "ORDER BY created_at DESC,id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()

    owner_table = connection.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type='table' AND name='generated_report_owners' LIMIT 1"
    ).fetchone()
    if owner_table is None:
        return []

    return connection.execute(
        "SELECT r.id,r.created_at,r.total_value_pln,r.total_gain_pln,"
        "r.risk_score,r.active_alerts,r.upcoming_events "
        "FROM generated_reports r "
        "JOIN generated_report_owners o "
        "ON o.generated_report_id=r.id AND o.user_id=? "
        "ORDER BY r.created_at DESC,r.id DESC LIMIT ?",
        (int(user_id), safe_limit),
    ).fetchall()


def render_text(report: dict[str, Any]) -> str:
    lines = [
        "INWESTOR 1.8 — RAPORT DZIENNY",
        f"Data wygenerowania: {report['generated_at']}",
        "",
        "PORTFEL",
        f"Wartość: {_fmt_money(report['portfolio']['total_value'])}",
        f"Wynik niezrealizowany: {_fmt_money(report['portfolio']['total_gain'])}",
        f"Zwrot: {report['portfolio']['return_pct']:+.2f}%",
        f"Liczba pozycji: {report['portfolio']['position_count']}",
        "",
        "NAJWIĘKSZE POZYCJE",
    ]
    for row in report["portfolio"]["positions"][:10]:
        lines.append(
            f"- {row['ticker']} {row['name']}: "
            f"{_fmt_money(_safe(row['value_pln']))}, "
            f"wynik {_fmt_money(_safe(row['unrealized_pln']))}"
        )

    lines.extend(
        [
            "",
            "RYZYKO",
            f"Ocena: {report['risk']['score']}/100",
            f"TOP 3: {report['risk']['top3_pct']:.1f}%",
            f"TOP 5: {report['risk']['top5_pct']:.1f}%",
        ]
    )
    for warning in report["risk"]["warnings"]:
        lines.append(f"- {warning}")

    lines.extend(["", "AKTYWNE ALERTY"])
    if report["alerts"]:
        for row in report["alerts"]:
            lines.append(
                f"- P{row['priority']} {row['ticker']} "
                f"{row['title']}: {row['reason']}"
            )
    else:
        lines.append("- Brak aktywnych alertów.")

    lines.extend(["", "NAJLEPSZE WYNIKI SKANERA"])
    for row in report["scanner_top"][:10]:
        lines.append(
            f"- {row['ticker']}: {row['score']}/100, "
            f"{row['scan_signal']}, RSI {row['rsi']:.1f}"
        )

    lines.extend(["", "RANKING TECHNICZNO-FUNDAMENTALNY"])
    for row in report["combined_top"][:10]:
        lines.append(
            f"- {row['ticker']}: {row['combined_score']:.0f}/100 "
            f"({row['combined_rating']})"
        )

    lines.extend(["", "KALENDARZ — 30 DNI"])
    if report["upcoming_events"]:
        for row in report["upcoming_events"]:
            lines.append(
                f"- {row['event_date']} {row['ticker']} — {row['event_type']}"
            )
    else:
        lines.append("- Brak wydarzeń.")

    lines.extend(["", "PLAN DZIAŁAŃ"])
    for item in report["recommendations"]:
        lines.append(f"- {item}")

    lines.extend(
        [
            "",
            "Raport ma charakter pomocniczy i nie jest rekomendacją inwestycyjną.",
        ]
    )
    return "\n".join(lines)


def render_html(report: dict[str, Any]) -> str:
    def h(value: Any) -> str:
        return html.escape(str(value))

    def table(headers, rows):
        head = "".join(f"<th>{h(header)}</th>" for header in headers)
        body = ""
        for row in rows:
            body += "<tr>" + "".join(f"<td>{h(cell)}</td>" for cell in row) + "</tr>"
        return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    positions = [
        [
            row["ticker"],
            row["name"],
            f"{_safe(row['shares']):.2f}",
            f"{_safe(row['current_price']):.4f}",
            _fmt_money(_safe(row["value_pln"])),
            _fmt_money(_safe(row["unrealized_pln"])),
            f"{_safe(row['return_pct']):+.2f}%",
        ]
        for row in report["portfolio"]["positions"]
    ]

    alerts = [
        [
            row["priority"],
            row["ticker"],
            row["category"],
            row["title"],
            row["reason"],
        ]
        for row in report["alerts"]
    ]

    scanner = [
        [
            row["ticker"],
            row["name"],
            row["market"],
            f"{row['price']:.4f}",
            row["score"],
            row["scan_signal"],
            row["trend"],
            f"{row['rsi']:.1f}",
        ]
        for row in report["scanner_top"]
    ]

    combined = [
        [
            row["ticker"],
            row["name"],
            f"{row['technical_score']:.0f}",
            f"{row['fundamental_score']:.0f}",
            f"{row['combined_score']:.0f}",
            row["combined_rating"],
        ]
        for row in report["combined_top"]
    ]

    events = [
        [
            row["event_date"],
            row["ticker"],
            row["company_name"],
            row["event_type"],
            row["status"],
        ]
        for row in report["upcoming_events"]
    ]

    recommendations = "".join(
        f"<li>{h(item)}</li>" for item in report["recommendations"]
    )
    risk_warnings = "".join(
        f"<li>{h(item)}</li>" for item in report["risk"]["warnings"]
    ) or "<li>Brak istotnych ostrzeżeń.</li>"

    return f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<title>Inwestor 1.8 — raport {h(report['report_date'])}</title>
<style>
body{{font-family:Arial,sans-serif;margin:28px;background:#f5f6f8;color:#202124}}
h1,h2{{color:#263238}}
.cards{{display:flex;gap:12px;flex-wrap:wrap}}
.card{{background:white;padding:14px 18px;border-radius:8px;box-shadow:0 1px 4px #bbb;min-width:180px}}
.value{{font-size:22px;font-weight:bold}}
table{{border-collapse:collapse;width:100%;background:white;margin:12px 0 24px}}
th,td{{border:1px solid #ddd;padding:7px;text-align:center}}
th{{background:#eceff1}}
.negative{{color:#b71c1c}} .positive{{color:#1b5e20}}
.note{{font-size:12px;color:#666}}
</style>
</head>
<body>
<h1>INWESTOR 1.8 — RAPORT DZIENNY</h1>
<p>Wygenerowano: {h(report['generated_at'])}</p>
<div class="cards">
<div class="card"><div>Wartość portfela</div><div class="value">{h(_fmt_money(report['portfolio']['total_value']))}</div></div>
<div class="card"><div>Wynik</div><div class="value">{h(_fmt_money(report['portfolio']['total_gain']))}</div></div>
<div class="card"><div>Zwrot</div><div class="value">{report['portfolio']['return_pct']:+.2f}%</div></div>
<div class="card"><div>Ryzyko</div><div class="value">{report['risk']['score']}/100</div></div>
<div class="card"><div>Alerty</div><div class="value">{len(report['alerts'])}</div></div>
<div class="card"><div>Wydarzenia 30 dni</div><div class="value">{len(report['upcoming_events'])}</div></div>
</div>

<h2>Portfel</h2>
{table(["Ticker","Spółka","Akcje","Kurs","Wartość","Wynik","Zwrot"], positions)}

<h2>Ryzyko</h2>
<p>TOP 3: <b>{report['risk']['top3_pct']:.1f}%</b> &nbsp; TOP 5: <b>{report['risk']['top5_pct']:.1f}%</b></p>
<ul>{risk_warnings}</ul>

<h2>Aktywne alerty</h2>
{table(["Priorytet","Ticker","Kategoria","Alert","Powód"], alerts) if alerts else "<p>Brak aktywnych alertów.</p>"}

<h2>Najlepsze wyniki skanera</h2>
{table(["Ticker","Spółka","Rynek","Kurs","Ocena","Sygnał","Trend","RSI"], scanner)}

<h2>Ranking techniczno-fundamentalny</h2>
{table(["Ticker","Spółka","Technika","Fundamenty","Łącznie","Ocena"], combined)}

<h2>Kalendarz — 30 dni</h2>
{table(["Data","Ticker","Spółka","Wydarzenie","Status"], events) if events else "<p>Brak wydarzeń.</p>"}

<h2>Plan działań</h2>
<ul>{recommendations}</ul>

<p class="note">Raport ma charakter pomocniczy i nie jest rekomendacją inwestycyjną.</p>
</body>
</html>"""


def export_positions_csv(report: dict[str, Any], path: Path) -> None:
    headers = [
        "ticker",
        "name",
        "account_type",
        "shares",
        "avg_price",
        "current_price",
        "currency",
        "value_pln",
        "unrealized_pln",
        "return_pct",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=headers, delimiter=";")
        writer.writeheader()
        for row in report["portfolio"]["positions"]:
            writer.writerow({key: row.get(key, "") for key in headers})


def create_report_files(report: dict[str, Any], folder: Path) -> dict[str, Path]:
    folder.mkdir(parents=True, exist_ok=True)
    stamp = report["generated_at"].replace(":", "-")
    html_path = folder / f"raport_dzienny_{stamp}.html"
    text_path = folder / f"raport_dzienny_{stamp}.txt"
    csv_path = folder / f"portfel_{stamp}.csv"

    html_path.write_text(render_html(report), encoding="utf-8")
    text_path.write_text(render_text(report), encoding="utf-8")
    export_positions_csv(report, csv_path)

    return {
        "html": html_path,
        "text": text_path,
        "csv": csv_path,
    }
