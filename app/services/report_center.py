from __future__ import annotations

import re

from datetime import date, datetime
import sqlite3
from typing import Any


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    return (
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=? LIMIT 1",
            (table,),
        ).fetchone()
        is not None
    )


def _owned_tickers(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    table: str,
    owner_table: str,
    owner_fk: str,
    enabled_clause: str = "",
) -> set[str]:
    if not _table_exists(connection, table) or not _table_exists(connection, owner_table):
        return set()

    sql = f"""
        SELECT DISTINCT UPPER(TRIM(x.ticker))
        FROM {table} x
        JOIN {owner_table} o ON o.{owner_fk}=x.id
        WHERE o.user_id=?
          AND COALESCE(TRIM(x.ticker),'')<>''
          {enabled_clause}
    """

    try:
        rows = connection.execute(sql, (int(user_id),)).fetchall()
    except sqlite3.Error:
        return set()

    return {
        str(row[0]).strip().upper()
        for row in rows
        if row[0]
    }


# GPW_REPORT_CENTER_OFFICIAL_METRICS_FIX1
# VOT_FIX5_HALF_YEAR_REPORT_SEMANTICS
def _official_report_period_type(connection, *, ticker: str, event_date: str) -> str:
    try:
        row=connection.execute("SELECT title FROM report_publications WHERE UPPER(ticker)=UPPER(?) AND event_date=? ORDER BY id DESC LIMIT 1",(ticker,event_date)).fetchone()
    except sqlite3.Error:
        return "QUARTERLY"
    if not row:
        return "QUARTERLY"
    try:
        title=str(row["title"] or "")
    except (KeyError,IndexError,TypeError):
        title=str(row[0] or "")
    n=(title.lower().replace("ó","o").replace("ł","l").replace("ś","s").replace("ż","z").replace("ź","z").replace("ć","c").replace("ń","n").replace("ę","e").replace("ą","a"))
    if "psr" in n or re.search(r"\bps\s*/\s*\d{4}\b", n, re.I) or "polrocz" in n:
        return "HALF_YEAR"
    if "raport roczny" in n or "wyniki finansowe r /" in n:
        return "ANNUAL"
    return "QUARTERLY"



# OPM_EAH_FIX1_TRUE_H1
def _half_year_override_comparison(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_date: str,
    current_period_end: str,
    statement: dict[str, Any],
) -> dict[str, Any] | None:
    try:
        current_day = datetime.strptime(current_period_end, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    if current_day.month != 6:
        return None
    prior_period_end = f"{current_day.year - 1:04d}-06-30"
    try:
        rows = connection.execute(
            "SELECT metric,value FROM report_metric_overrides "
            "WHERE UPPER(ticker)=UPPER(?) AND event_date=? AND period_end=? "
            "ORDER BY id DESC",
            (ticker, event_date, prior_period_end),
        ).fetchall()
    except sqlite3.Error:
        return None
    prior = {}
    for row in rows:
        try:
            key, value = str(row["metric"] or "").lower(), row["value"]
        except (KeyError, IndexError, TypeError):
            key, value = str(row[0] or "").lower(), row[1]
        if key not in prior and value is not None:
            prior[key] = value
    comparable = sum(
        statement.get(k) is not None and prior.get(k) is not None
        for k in ("revenue", "ebitda", "ebit", "net_income")
    )
    if comparable < 2:
        return None
    metrics = {}
    for field in ("revenue","ebitda","ebit","net_income","eps","free_cash_flow"):
        metrics[field] = {
            "qoq_pct": None,
            "yoy_pct": _pct_change(statement.get(field), prior.get(field)),
        }
    return {
        "previous_period_end": None,
        "yoy_period_end": prior_period_end,
        "metrics": metrics,
        "margins": {
            "ebitda_pct": _statement_margin(statement, "ebitda"),
            "ebit_pct": _statement_margin(statement, "ebit"),
            "net_income_pct": _statement_margin(statement, "net_income"),
        },
    }

def _gpw_official_statement_from_overrides(connection, *, ticker: str, event_date: str):
    try:
        exists = connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='report_metric_overrides'").fetchone()
        if exists is None:
            return None
        rows = connection.execute("SELECT period_end,metric,value,currency,source,source_published_at FROM report_metric_overrides WHERE UPPER(ticker)=UPPER(?) AND event_date=? ORDER BY period_end DESC,id DESC", (ticker,event_date)).fetchall()
    except Exception:
        return None
    if not rows:
        return None
    def g(row, key, index):
        try: return row[key]
        except (KeyError, IndexError, TypeError): return row[index]
    period_end = str(g(rows[0], "period_end", 0) or "")
    rows = [r for r in rows if str(g(r, "period_end", 0) or "") == period_end]
    metrics = {str(g(r,"metric",1) or "").lower(): g(r,"value",2) for r in rows}
    if sum(metrics.get(k) is not None for k in ("revenue","ebitda","ebit","net_income")) < 2:
        return None
    currency = next((str(g(r,"currency",3) or "") for r in rows if g(r,"currency",3)), "PLN")
    sources=[]
    for r in rows:
        src=str(g(r,"source",4) or "")
        if src and src not in sources: sources.append(src)
    reported = next((str(g(r,"source_published_at",5) or "") for r in rows if g(r,"source_published_at",5)), event_date)
    report_period_type = _official_report_period_type(connection, ticker=ticker, event_date=event_date)
    st={"market":"GPW","ticker":ticker.upper(),"period_end":period_end,"period_type":report_period_type,"currency":currency,"revenue":metrics.get("revenue"),"ebitda":metrics.get("ebitda"),"ebit":metrics.get("ebit"),"net_income":metrics.get("net_income"),"eps":metrics.get("eps"),"operating_cash_flow":metrics.get("operating_cash_flow"),"free_cash_flow":metrics.get("free_cash_flow"),"source":" + ".join(sources) or "OFFICIAL_REPORT","reported_at":reported,"official_report_metrics":True}
    if report_period_type == "HALF_YEAR":
        h1_comparison = _half_year_override_comparison(
            connection,
            ticker=ticker,
            event_date=event_date,
            current_period_end=period_end,
            statement=st,
        )
        st["report_period_semantics"]="HALF_YEAR"
        if h1_comparison is not None:
            st["comparison"] = h1_comparison
            st["half_year_comparable"] = True
            st["assessment"] = _financial_statement_assessment(st)
            st["assessment"]["disclaimer"] = (
                "Ocena raportu półrocznego oparta na skumulowanych, "
                "porównywalnych danych H1/H1 z oficjalnej publikacji."
            )
        else:
            st["comparison"]={"previous_period_end":None,"yoy_period_end":None,"metrics":{f:{"qoq_pct":None,"yoy_pct":None} for f in ("revenue","ebitda","ebit","net_income","eps","free_cash_flow")},"margins":{"ebitda_pct":_statement_margin(st,"ebitda"),"ebit_pct":_statement_margin(st,"ebit"),"net_income_pct":_statement_margin(st,"net_income")}}
            st["assessment"]={"version":"RC1.4a","method":"ACTUAL_FINANCIALS","score":None,"rating":"BRAK DANYCH","raw_score":0.0,"max_score":0.0,"coverage_pct":0.0,"strengths":[],"weaknesses":[],"evidence":[],"disclaimer":"Raport półroczny wykryty poprawnie. Dane kwartalne nie są oceniane jako H1."}
            st["assessment_blocked_reason"]="HALF_YEAR_REQUIRES_COMPARABLE_H1_DATA"
    else:
        st["comparison"] = _financial_statement_comparison(connection, statement=st)
        st["assessment"] = _financial_statement_assessment(st)
    return st


def _financial_statement_summary(
    connection: sqlite3.Connection,
    *,
    market: str | None = None,
    ticker: str,
    event_date: str,
) -> dict[str, Any] | None:
    try:
        event_day = datetime.strptime(str(event_date), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None

    year = event_day.year
    month = event_day.month

    if month <= 3:
        expected_period_end = f"{year - 1:04d}-12-31"
    elif month <= 6:
        expected_period_end = f"{year:04d}-03-31"
    elif month <= 9:
        expected_period_end = f"{year:04d}-06-30"
    else:
        expected_period_end = f"{year:04d}-09-30"

    row = connection.execute(
        """
        SELECT
            id,
            market,
            ticker,
            period_end,
            period_type,
            fiscal_year,
            fiscal_quarter,
            currency,
            revenue,
            ebitda,
            ebit,
            net_income,
            eps,
            operating_cash_flow,
            free_cash_flow,
            source,
            reported_at
        FROM financial_statements
        WHERE (? = '' OR UPPER(TRIM(market)) = ?)
          AND UPPER(TRIM(ticker)) = ?
          AND period_end = ?
          AND COALESCE(NULLIF(SUBSTR(reported_at, 1, 10), ''), period_end) <= ?
        ORDER BY
            CASE WHEN period_type = 'QUARTERLY' THEN 0 ELSE 1 END,
            id DESC
        LIMIT 1
        """,
        (
            str(market or "").strip().upper(),
            str(market or "").strip().upper(),
            str(ticker or "").strip().upper(),
            expected_period_end,
            str(event_date),
        ),
    ).fetchone()

    if row is None:
        return None

    statement = dict(row)

    # RC1.5b2: official report metrics override only Report Center's view.
    # The canonical Financial Statements cache remains untouched and keeps
    # provider provenance (for example YAHOO_FINANCE).
    try:
        from app.services.report_metric_overrides import (
            apply_report_metric_overrides,
            get_report_metric_overrides,
        )
        official_overrides = get_report_metric_overrides(
            connection,
            ticker=ticker,
            event_date=str(event_date),
            period_end=expected_period_end,
        )
        statement = apply_report_metric_overrides(
            statement,
            official_overrides,
        )
    except Exception:
        # Report Center remains compatible with legacy/minimal databases.
        pass

    statement["comparison"] = _financial_statement_comparison(
        connection,
        statement=statement,
    )
    statement["assessment"] = _financial_statement_assessment(statement)
    return statement


def _pct_change(current: Any, previous: Any) -> float | None:
    try:
        current_value = float(current)
        previous_value = float(previous)
    except (TypeError, ValueError):
        return None

    if previous_value == 0:
        return None

    return ((current_value - previous_value) / abs(previous_value)) * 100.0


def _statement_margin(statement: dict[str, Any], field: str) -> float | None:
    try:
        revenue = float(statement.get("revenue"))
        value = float(statement.get(field))
    except (TypeError, ValueError):
        return None

    if revenue == 0:
        return None

    return value / revenue * 100.0


def _quarter_end_offset(period_end: str, offset_quarters: int) -> str | None:
    try:
        current = datetime.strptime(str(period_end), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None

    if current.month not in (3, 6, 9, 12):
        return None

    quarter_index = current.year * 4 + ((current.month - 1) // 3)
    target_index = quarter_index + int(offset_quarters)
    target_year, target_quarter_index = divmod(target_index, 4)
    target_month = (target_quarter_index + 1) * 3
    target_day = 31 if target_month in (3, 12) else 30

    return f"{target_year:04d}-{target_month:02d}-{target_day:02d}"


def _financial_statement_for_period(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    period_end: str,
    period_type: str,
) -> dict[str, Any] | None:
    row = connection.execute(
        """
        SELECT
            id,
            market,
            ticker,
            period_end,
            period_type,
            fiscal_year,
            fiscal_quarter,
            currency,
            revenue,
            ebitda,
            ebit,
            net_income,
            eps,
            operating_cash_flow,
            free_cash_flow,
            source,
            reported_at
        FROM financial_statements
        WHERE UPPER(TRIM(market)) = ?
          AND UPPER(TRIM(ticker)) = ?
          AND period_end = ?
          AND period_type = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (
            str(market or "").strip().upper(),
            str(ticker or "").strip().upper(),
            str(period_end or ""),
            str(period_type or "").strip().upper(),
        ),
    ).fetchone()

    return dict(row) if row is not None else None


def _financial_statement_comparison(
    connection: sqlite3.Connection,
    *,
    statement: dict[str, Any],
) -> dict[str, Any]:
    period_type = str(statement.get("period_type") or "").strip().upper()
    period_end = str(statement.get("period_end") or "")
    market = str(statement.get("market") or "").strip().upper()
    ticker = str(statement.get("ticker") or "").strip().upper()

    previous_period_end: str | None = None
    yoy_period_end: str | None = None

    if period_type == "QUARTERLY":
        previous_period_end = _quarter_end_offset(period_end, -1)
        yoy_period_end = _quarter_end_offset(period_end, -4)
    elif period_type == "ANNUAL":
        yoy_period_end = _quarter_end_offset(period_end, -4)

    previous = (
        _financial_statement_for_period(
            connection,
            market=market,
            ticker=ticker,
            period_end=previous_period_end,
            period_type=period_type,
        )
        if previous_period_end
        else None
    )
    yoy = (
        _financial_statement_for_period(
            connection,
            market=market,
            ticker=ticker,
            period_end=yoy_period_end,
            period_type=period_type,
        )
        if yoy_period_end
        else None
    )

    metrics: dict[str, dict[str, float | None]] = {}
    for field in (
        "revenue",
        "ebitda",
        "ebit",
        "net_income",
        "eps",
        "free_cash_flow",
    ):
        metrics[field] = {
            "qoq_pct": _pct_change(
                statement.get(field),
                previous.get(field) if previous else None,
            ),
            "yoy_pct": _pct_change(
                statement.get(field),
                yoy.get(field) if yoy else None,
            ),
        }

    return {
        "previous_period_end": previous.get("period_end") if previous else None,
        "yoy_period_end": yoy.get("period_end") if yoy else None,
        "metrics": metrics,
        "margins": {
            "ebitda_pct": _statement_margin(statement, "ebitda"),
            "ebit_pct": _statement_margin(statement, "ebit"),
            "net_income_pct": _statement_margin(statement, "net_income"),
        },
    }


def _assessment_metric_score(value: Any, weight: float) -> float | None:
    # Deterministyczna punktacja dynamiki procentowej.
    try:
        change = float(value)
    except (TypeError, ValueError):
        return None

    if change >= 10.0:
        factor = 1.0
    elif change >= 3.0:
        factor = 0.8
    elif change >= 0.0:
        factor = 0.6
    elif change > -5.0:
        factor = 0.35
    elif change > -15.0:
        factor = 0.15
    else:
        factor = 0.0

    return round(float(weight) * factor, 4)


def _financial_statement_assessment(statement: dict[str, Any]) -> dict[str, Any]:
    # Ocena wyłącznie z rzeczywistych danych i ścisłych porównań.
    comparison = statement.get("comparison") or {}
    metrics = comparison.get("metrics") or {}
    margins = comparison.get("margins") or {}

    metric_specs = (
        ("revenue", "Przychody", 2.0),
        ("ebitda", "EBITDA", 2.0),
        ("ebit", "EBIT", 1.0),
        ("net_income", "Zysk netto", 2.0),
        ("free_cash_flow", "FCF", 1.0),
    )

    raw_score = 0.0
    max_score = 0.0
    evidence = []
    strengths = []
    weaknesses = []

    for field, label, weight in metric_specs:
        yoy = (metrics.get(field) or {}).get("yoy_pct")
        points = _assessment_metric_score(yoy, weight)
        if points is None:
            continue

        yoy_value = float(yoy)
        raw_score += points
        max_score += weight
        evidence.append(
            {
                "key": f"{field}_yoy",
                "label": f"{label} r/r",
                "value_pct": round(yoy_value, 4),
                "points": round(points, 4),
                "max_points": weight,
            }
        )

        wording = {
            "revenue": {
                "strong": "Przychody rosną dwucyfrowo r/r.",
                "positive": "Przychody wyraźnie rosną r/r.",
                "weak": "Przychody wyraźnie spadają r/r.",
                "negative": "Przychody spadają r/r.",
            },
            "ebitda": {
                "strong": "EBITDA rośnie dwucyfrowo r/r.",
                "positive": "EBITDA wyraźnie rośnie r/r.",
                "weak": "EBITDA wyraźnie spada r/r.",
                "negative": "EBITDA spada r/r.",
            },
            "ebit": {
                "strong": "EBIT rośnie dwucyfrowo r/r.",
                "positive": "EBIT wyraźnie rośnie r/r.",
                "weak": "EBIT wyraźnie spada r/r.",
                "negative": "EBIT spada r/r.",
            },
            "net_income": {
                "strong": "Zysk netto rośnie dwucyfrowo r/r.",
                "positive": "Zysk netto wyraźnie rośnie r/r.",
                "weak": "Zysk netto wyraźnie spada r/r.",
                "negative": "Zysk netto spada r/r.",
            },
            "free_cash_flow": {
                "strong": "FCF rośnie dwucyfrowo r/r.",
                "positive": "FCF wyraźnie rośnie r/r.",
                "weak": "FCF wyraźnie spada r/r.",
                "negative": "FCF spada r/r.",
            },
        }.get(field, {})

        if yoy_value >= 10.0:
            strengths.append(wording.get("strong", f"{label} rośnie dwucyfrowo r/r."))
        elif yoy_value >= 3.0:
            strengths.append(wording.get("positive", f"{label} wyraźnie rośnie r/r."))
        elif yoy_value <= -15.0:
            weaknesses.append(wording.get("weak", f"{label} wyraźnie spada r/r."))
        elif yoy_value <= -5.0:
            weaknesses.append(wording.get("negative", f"{label} spada r/r."))

    available_margins = []
    for key in ("ebitda_pct", "ebit_pct", "net_income_pct"):
        value = margins.get(key)
        try:
            available_margins.append(float(value))
        except (TypeError, ValueError):
            pass

    if available_margins:
        positive = sum(value > 0 for value in available_margins)
        margin_points = positive / len(available_margins)
        raw_score += margin_points
        max_score += 1.0
        evidence.append(
            {
                "key": "margins",
                "label": "Rentowność marż",
                "value_pct": None,
                "points": round(margin_points, 4),
                "max_points": 1.0,
            }
        )
        if positive == len(available_margins):
            strengths.append("Raport utrzymuje dodatnie dostępne marże.")
        elif positive == 0:
            weaknesses.append("Wszystkie dostępne marże są niedodatnie.")

    qoq_values = []
    for field in ("revenue", "ebitda", "ebit", "net_income", "free_cash_flow"):
        value = (metrics.get(field) or {}).get("qoq_pct")
        try:
            qoq_values.append(float(value))
        except (TypeError, ValueError):
            pass

    if qoq_values:
        non_negative = sum(value >= 0 for value in qoq_values)
        qoq_points = non_negative / len(qoq_values)
        raw_score += qoq_points
        max_score += 1.0
        evidence.append(
            {
                "key": "qoq_stability",
                "label": "Stabilność k/k",
                "value_pct": None,
                "points": round(qoq_points, 4),
                "max_points": 1.0,
            }
        )
        if non_negative == len(qoq_values):
            strengths.append("Wszystkie dostępne kluczowe dynamiki k/k są nieujemne.")
        elif non_negative == 0:
            weaknesses.append("Wszystkie dostępne kluczowe dynamiki k/k są ujemne.")

    score = round(raw_score / max_score * 10.0, 1) if max_score > 0 else None
    coverage_pct = round(max_score / 10.0 * 100.0, 1)

    if score is None:
        rating = "BRAK DANYCH"
    elif score >= 8.0:
        rating = "BARDZO DOBRY"
    elif score >= 6.5:
        rating = "DOBRY"
    elif score >= 5.0:
        rating = "MIESZANY"
    elif score >= 3.5:
        rating = "SŁABY"
    else:
        rating = "BARDZO SŁABY"

    return {
        "version": "RC1.4a",
        "method": "ACTUAL_FINANCIALS",
        "score": score,
        "rating": rating,
        "raw_score": round(raw_score, 4),
        "max_score": round(max_score, 4),
        "coverage_pct": coverage_pct,
        "strengths": strengths[:5],
        "weaknesses": weaknesses[:5],
        "evidence": evidence,
        "disclaimer": (
            "Ocena automatyczna oparta wyłącznie na dostępnych rzeczywistych "
            "wynikach i ścisłych okresach porównawczych; nie jest prognozą."
        ),
    }


def build_report_center(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    watchlist_tickers: set[str] | None = None,
) -> dict[str, Any]:
    """Build read-only Report Center data for the authenticated user."""

    today = date.today().isoformat()

    portfolio: set[str] = set()

    if _table_exists(connection, "trades") and _table_exists(connection, "trade_owners"):
        rows = connection.execute(
            """
            SELECT UPPER(TRIM(t.ticker)) AS ticker
            FROM trades t
            JOIN trade_owners o
              ON o.trade_id=t.id
             AND o.user_id=?
            WHERE COALESCE(TRIM(t.ticker),'')<>''
            GROUP BY UPPER(TRIM(t.ticker))
            HAVING SUM(
                CASE
                    WHEN UPPER(COALESCE(t.side,''))='BUY' THEN COALESCE(t.quantity,0)
                    WHEN UPPER(COALESCE(t.side,''))='SELL' THEN -COALESCE(t.quantity,0)
                    ELSE 0
                END
            ) > 0.0000001
            """,
            (int(user_id),),
        ).fetchall()

        portfolio = {
            str(row[0]).strip().upper()
            for row in rows
            if row[0]
        }

    watchlist = {
        str(ticker).strip().upper()
        for ticker in (watchlist_tickers or set())
        if str(ticker or "").strip()
    }

    if not _table_exists(connection, "calendar_event_owners"):
        rows = []
    else:
        rows = connection.execute(
            """
            SELECT
                e.id,
                e.ticker,
                e.company_name,
                e.event_type,
                e.event_date,
                e.status,
                e.source,
                e.notes
            FROM calendar_events e
            JOIN calendar_event_owners o
              ON o.calendar_event_id=e.id
             AND o.user_id=?
            WHERE UPPER(COALESCE(e.event_type,'')) LIKE '%RAPORT%'
            ORDER BY e.event_date,e.ticker,e.source,e.id
            """,
            (int(user_id),),
        ).fetchall()

    # REPORT_CALENDAR_FIX2: exclude Yahoo GPW earnings estimates from presentation.
    # Preserve historical database records and all non-GPW Yahoo events.
    gpw_tickers = set()
    if _table_exists(connection, "instruments"):
        gpw_tickers.update(str(r[0]).strip().upper() for r in connection.execute(
            "SELECT ticker FROM instruments WHERE UPPER(COALESCE(market,''))='GPW'"
        ).fetchall() if r[0])
    if _table_exists(connection, "watchlist"):
        watchlist_cols = {str(r[1]) for r in connection.execute("PRAGMA table_info(watchlist)").fetchall()}
        if "market" in watchlist_cols:
            gpw_tickers.update(str(r[0]).strip().upper() for r in connection.execute(
                "SELECT ticker FROM watchlist WHERE UPPER(COALESCE(market,''))='GPW'"
            ).fetchall() if r[0])
    rows = [r for r in rows if not (
        str(dict(r).get("source") or "").strip().upper() == "YFINANCE"
        and str(dict(r).get("event_type") or "").strip().upper() == "RAPORT — WYNIKI"
        and str(dict(r).get("ticker") or "").strip().upper() in gpw_tickers
    )]

    # HA10 Report Flow FIX1 — canonical GPW calendar presentation.
    # A Strefa Inwestorow date wins over competing future Yahoo estimates for
    # the same ticker. Historical Yahoo rows remain available as history.
    canonical_future_tickers = {
        str(dict(row).get("ticker") or "").strip().upper()
        for row in rows
        if str(dict(row).get("source") or "").strip().upper() == "STREFA_INWESTOROW"
        and str(dict(row).get("event_date") or "") >= today
    }
    rows = [
        row for row in rows
        if not (
            str(dict(row).get("source") or "").strip().upper() == "YFINANCE"
            and str(dict(row).get("event_date") or "") >= today
            and str(dict(row).get("ticker") or "").strip().upper() in canonical_future_tickers
        )
    ]

    items: list[dict[str, Any]] = []

    for row in rows:
        item = dict(row)
        ticker = str(item.get("ticker") or "").strip().upper()

        item["ticker"] = ticker
        item["in_portfolio"] = ticker in portfolio
        item["in_watchlist"] = ticker in watchlist
        item["mine"] = bool(
            item["in_portfolio"] or item["in_watchlist"]
        )
        item["financial_statement"] = None
        if str(item.get("event_date") or "") <= today:
            item["financial_statement"] = _financial_statement_summary(
                connection,
                market=str(item.get("market") or ""),
                ticker=ticker,
                event_date=str(item.get("event_date") or ""),
            )

        # GPW_REPORT_PROCESSING_FIX1: resolve publication before official fallback.
        item["publication"] = None
        try:
            from app.services.gpw_report_publication import get_report_publication
            item["publication"] = get_report_publication(
                connection,
                ticker=ticker,
                event_date=str(item.get("event_date") or ""),
            )
        except Exception:
            item["publication"] = None

        # PEP_CURRENCY_FIX1:
        # A detected GPW publication with verified OFFICIAL_REPORT overrides is
        # authoritative for Report Center. Prefer it even when canonical/Yahoo
        # data exists, preventing USD or foreign fallback metrics from leaking
        # into a PLN official report.
        if (
            item["publication"]
            and str(item.get("market") or "").strip().upper() == "GPW"
            and str(item.get("event_date") or "") <= today
        ):
            official_statement = _gpw_official_statement_from_overrides(
                connection,
                ticker=ticker,
                event_date=str(item.get("event_date") or ""),
            )
            if official_statement is not None:
                item["financial_statement"] = official_statement
        elif (
            item["financial_statement"] is None
            and item["publication"]
            and str(item.get("event_date") or "") <= today
        ):
            item["financial_statement"] = _gpw_official_statement_from_overrides(
                connection,
                ticker=ticker,
                event_date=str(item.get("event_date") or ""),
            )

        item["has_financial_statement"] = bool(item["financial_statement"])
        item["has_publication"] = bool(item["publication"])
        if item["publication"]:
            item["publication_source"] = str(item["publication"].get("source") or "")
            item["publication_url"] = str(item["publication"].get("url") or "")
            item["published_at"] = str(item["publication"].get("published_at") or "")
            item["status"] = "OCENIONE" if item["has_financial_statement"] else "RAPORT OPUBLIKOWANY"
        elif item["has_financial_statement"]:
            item["status"] = "OCENIONE"

        items.append(item)

    # VOT_FIX6_PUBLICATION_ONLY_REPORT_CENTER
    # A real detected publication must be visible in Report Center even when
    # the calendar did not contain/own the historical report date.  Limit the
    # fallback strictly to the authenticated user's portfolio/watchlist and
    # deduplicate by (ticker, event_date), so normal calendar rows still win.
    existing_report_keys = {
        (
            str(item.get("ticker") or "").strip().upper(),
            str(item.get("event_date") or ""),
        )
        for item in items
        if str(item.get("ticker") or "").strip()
        and str(item.get("event_date") or "")
    }
    mine_tickers = portfolio | watchlist

    if mine_tickers and _table_exists(connection, "report_publications"):
        try:
            publication_rows = connection.execute(
                """
                SELECT id,ticker,company_name,event_date,published_at,title,url,source
                FROM report_publications
                WHERE COALESCE(TRIM(ticker),'')<>''
                  AND COALESCE(TRIM(event_date),'')<>''
                  AND event_date<=?
                ORDER BY event_date,ticker,id
                """,
                (today,),
            ).fetchall()
        except sqlite3.Error:
            publication_rows = []

        for publication_row in publication_rows:
            publication = dict(publication_row)
            ticker = str(publication.get("ticker") or "").strip().upper()
            event_date = str(publication.get("event_date") or "")
            key = (ticker, event_date)
            if ticker not in mine_tickers or key in existing_report_keys:
                continue

            financial_statement = _gpw_official_statement_from_overrides(
                connection,
                ticker=ticker,
                event_date=event_date,
            )
            items.append(
                {
                    "id": f"publication:{publication.get('id')}",
                    "ticker": ticker,
                    "company_name": str(publication.get("company_name") or ticker),
                    "event_type": "RAPORT — WYKRYTA PUBLIKACJA",
                    "event_date": event_date,
                    "status": "OCENIONE" if financial_statement else "RAPORT OPUBLIKOWANY",
                    "source": str(publication.get("source") or ""),
                    "notes": "Raport wykryty z publikacji mimo braku zgodnego wpisu w kalendarzu.",
                    "report_type": "Wykryta publikacja",
                    "missing_date": False,
                    "in_portfolio": ticker in portfolio,
                    "in_watchlist": ticker in watchlist,
                    "mine": True,
                    "financial_statement": financial_statement,
                    "has_financial_statement": bool(financial_statement),
                    "publication": publication,
                    "has_publication": True,
                    "publication_source": str(publication.get("source") or ""),
                    "publication_url": str(publication.get("url") or ""),
                    "published_at": str(publication.get("published_at") or ""),
                }
            )
            existing_report_keys.add(key)

    report_tickers = {
        str(item.get("ticker") or "").strip().upper()
        for item in items
        if str(item.get("ticker") or "").strip()
    }

    missing_portfolio = sorted(portfolio - report_tickers)

    for ticker in missing_portfolio:
        company_name = ticker

        if _table_exists(connection, "calendar_events") and _table_exists(connection, "calendar_event_owners"):
            company_row = connection.execute(
                """
                SELECT COALESCE(NULLIF(TRIM(e.company_name),''), e.ticker)
                FROM calendar_events e
                JOIN calendar_event_owners o
                  ON o.calendar_event_id=e.id
                 AND o.user_id=?
                WHERE UPPER(TRIM(e.ticker))=?
                ORDER BY
                    CASE WHEN COALESCE(TRIM(e.company_name),'')<>'' THEN 0 ELSE 1 END,
                    e.event_date DESC,
                    e.id DESC
                LIMIT 1
                """,
                (int(user_id), ticker),
            ).fetchone()

            if company_row and company_row[0]:
                company_name = str(company_row[0]).strip()

        items.append(
            {
                "id": f"missing-report:{ticker}",
                "ticker": ticker,
                "company_name": company_name,
                "event_type": "RAPORT — BRAK TERMINU",
                "event_date": "",
                "status": "BRAK TERMINU",
                "source": "",
                "notes": "Brak terminu raportu w aktualnym kalendarzu.",
                "report_type": "Brak terminu raportu",
                "missing_date": True,
                "in_portfolio": True,
                "in_watchlist": ticker in watchlist,
                "mine": True,
                "financial_statement": None,
                "has_financial_statement": False,
                "publication": None,
                "has_publication": False,
            }
        )

    items.sort(
        key=lambda item: (
            bool(item.get("missing_date")),
            str(item.get("event_date") or "9999-12-31"),
            str(item.get("ticker") or ""),
        )
    )

    return {
        "as_of": today,
        "count": len(items),
        "missing_date_count": sum(bool(item.get("missing_date")) for item in items),
        "results_available_count": sum(bool(item.get("has_financial_statement")) for item in items),
        "upcoming_count": sum(
            str(item.get("event_date") or "") >= today
            for item in items
        ),
        "past_count": sum(
            str(item.get("event_date") or "") < today
            for item in items
        ),
        "my_count": sum(
            bool(item.get("mine"))
            for item in items
        ),
        "items": items,
    }
