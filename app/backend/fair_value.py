from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import sqlite3
from typing import Any

from app.backend.dcf_valuation import dcf_valuation

# RC1.8.1h — Fair Value Reliability Guard
_RC181H_MODEL_BOUNDS = {
    "EARNINGS_MULTIPLE": (0.80, 1.60),
    "BOOK_VALUE": (0.80, 1.60),
    "EV_EBITDA": (0.80, 1.60),
    "FCF_YIELD": (0.70, 1.75),
    "DCF": (0.70, 1.75),
    "COMPARABLES": (0.70, 1.80),
}

def _rc181h_clamp(value, low, high):
    return max(low, min(high, value))

def _apply_fair_value_reliability_guard_rc181h(models, warnings, current_price):
    try:
        price = float(current_price or 0.0)
    except (TypeError, ValueError):
        price = 0.0

    copied = [dict(item) for item in (models or [])]
    warning_list = list(warnings or [])
    metadata = {
        "adjusted_models": 0,
        "weak_dcf": False,
        "comparables_limited": False,
        "raw_dispersion_pct": None,
        "confidence_penalty": 0,
    }

    if price <= 0:
        return copied, warning_list, metadata

    raw_values = []
    for item in copied:
        try:
            value = float(item.get("fair_value") or 0.0)
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            raw_values.append(value)

    if len(raw_values) >= 2:
        ordered = sorted(raw_values)
        mid = len(ordered) // 2
        median = ordered[mid] if len(ordered) % 2 else (
            ordered[mid - 1] + ordered[mid]
        ) / 2.0
        if median > 0:
            metadata["raw_dispersion_pct"] = round(
                (max(ordered) - min(ordered)) / median * 100.0,
                1,
            )

    weak_fcf_history = any(
        "brak wystarczającej historii fcf" in str(msg).lower()
        for msg in warning_list
    )

    adjusted = []
    for item in copied:
        model = str(item.get("model") or "").upper()
        bounds = _RC181H_MODEL_BOUNDS.get(model)
        if not bounds:
            adjusted.append(item)
            continue

        try:
            value = float(item.get("fair_value") or 0.0)
        except (TypeError, ValueError):
            value = 0.0

        if value <= 0:
            adjusted.append(item)
            continue

        low_mult, high_mult = bounds

        if model == "DCF" and weak_fcf_history:
            high_mult = min(high_mult, 1.50)
            item["weight"] = max(
                1,
                int(round(float(item.get("weight") or 0) * 0.50)),
            )
            metadata["weak_dcf"] = True

        original = value
        bounded = _rc181h_clamp(
            original,
            price * low_mult,
            price * high_mult,
        )

        if abs(bounded - original) > 0.005:
            item["fair_value"] = round(bounded, 2)
            metadata["adjusted_models"] += 1
            details = str(item.get("details") or "")
            suffix = f"Reliability Guard: {original:.2f} → {bounded:.2f}"
            item["details"] = f"{details} · {suffix}" if details else suffix

            if model == "COMPARABLES":
                item["weight"] = max(
                    1,
                    int(round(float(item.get("weight") or 0) * 0.50)),
                )
                metadata["comparables_limited"] = True

        adjusted.append(item)

    penalty = min(18, metadata["adjusted_models"] * 4)
    if metadata["weak_dcf"]:
        penalty += 12
    if metadata["comparables_limited"]:
        penalty += 8

    raw_dispersion = metadata.get("raw_dispersion_pct")
    if raw_dispersion is not None:
        if raw_dispersion >= 100:
            penalty += 15
        elif raw_dispersion >= 65:
            penalty += 10
        elif raw_dispersion >= 40:
            penalty += 5

    metadata["confidence_penalty"] = min(45, penalty)

    if metadata["adjusted_models"]:
        warning_list.append(
            "[RELIABILITY] Ograniczono skrajny rerating/de-rating "
            f"w {metadata['adjusted_models']} modelach."
        )
    if metadata["weak_dcf"]:
        warning_list.append(
            "[RELIABILITY] DCF ma ograniczoną wagę i upside: "
            "brak wystarczającej historii FCF."
        )
    if metadata["comparables_limited"]:
        warning_list.append(
            "[RELIABILITY] Comparables przekraczał bezpieczny zakres "
            "względem ceny rynkowej; obniżono jego wagę."
        )
    if metadata["confidence_penalty"]:
        warning_list.append(
            "[RELIABILITY] Kara Confidence FV: "
            f"-{metadata['confidence_penalty']} pkt."
        )

    return adjusted, warning_list, metadata
from app.backend.comparable_valuation import comparable_valuation


def _ensure_tables(connection: sqlite3.Connection) -> None:
    connection.executescript("""
    CREATE TABLE IF NOT EXISTS fair_value_proposals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        market TEXT NOT NULL,
        ticker TEXT NOT NULL,
        currency TEXT NOT NULL DEFAULT '',
        current_price REAL,
        proposed_fair_value REAL NOT NULL,
        confidence_score INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDING',
        models_json TEXT NOT NULL DEFAULT '[]',
        warnings_json TEXT NOT NULL DEFAULT '[]',
        fundamentals_updated_at TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        reviewed_at TEXT NOT NULL DEFAULT '',
        review_note TEXT NOT NULL DEFAULT ''
    );
    CREATE INDEX IF NOT EXISTS idx_fv_proposals_market_ticker
        ON fair_value_proposals(market,ticker,created_at DESC);
    CREATE TABLE IF NOT EXISTS fair_value_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        proposal_id INTEGER NOT NULL,
        market TEXT NOT NULL,
        ticker TEXT NOT NULL,
        action TEXT NOT NULL,
        fair_value REAL NOT NULL,
        created_at TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT ''
    );
    """)
    connection.commit()


def _number(value: Any) -> float | None:
    try:
        number=float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _latest_price(connection: sqlite3.Connection, market: str, ticker: str) -> float | None:
    table = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='market_quotes'"
    ).fetchone()
    row = None
    if table is not None:
        row = connection.execute(
            "SELECT price FROM market_quotes "
            "WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) "
            "ORDER BY quote_time DESC LIMIT 1",
            (market, ticker),
        ).fetchone()
    if row is None:
        row = connection.execute(
            "SELECT price FROM quotes WHERE UPPER(ticker)=UPPER(?) LIMIT 1",
            (ticker,),
        ).fetchone()
    return _number(row[0]) if row else None


def _fundamental(connection: sqlite3.Connection, market: str, ticker: str) -> dict[str, Any]:
    row=connection.execute("SELECT * FROM fundamentals WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?) ORDER BY updated_at DESC LIMIT 1",(market,ticker)).fetchone()
    if row is None:
        raise ValueError(f"Brak danych fundamentalnych dla {market}:{ticker}.")
    return dict(row)


def _sector_profile(row: dict[str, Any]) -> dict[str, float]:
    sector=str(row.get('sector') or '').strip().lower()
    industry=str(row.get('industry') or '').strip().lower()
    profiles={
        'utilities': {'pe':8.0,'pb':1.0,'ev':5.5,'fcf_yield':0.065},
        'financial services': {'pe':10.0,'pb':1.6,'ev':7.0,'fcf_yield':0.070},
        'basic materials': {'pe':10.0,'pb':1.4,'ev':6.5,'fcf_yield':0.070},
        'industrials': {'pe':11.0,'pb':1.5,'ev':7.0,'fcf_yield':0.065},
        'energy': {'pe':9.0,'pb':1.3,'ev':5.5,'fcf_yield':0.075},
        'real estate': {'pe':10.0,'pb':1.0,'ev':8.0,'fcf_yield':0.065},
        'consumer cyclical': {'pe':14.0,'pb':2.0,'ev':9.0,'fcf_yield':0.055},
        'consumer defensive': {'pe':14.0,'pb':2.0,'ev':9.0,'fcf_yield':0.055},
        'healthcare': {'pe':16.0,'pb':2.5,'ev':10.0,'fcf_yield':0.050},
        'technology': {'pe':18.0,'pb':3.0,'ev':11.0,'fcf_yield':0.045},
        'communication services': {'pe':14.0,'pb':2.0,'ev':9.0,'fcf_yield':0.055},
    }
    profile=dict(profiles.get(sector,{'pe':12.0,'pb':1.5,'ev':8.0,'fcf_yield':0.055}))
    if 'regulated' in industry and sector=='utilities':
        profile.update({'pe':7.5,'pb':0.95,'ev':5.0,'fcf_yield':0.070})
    return profile



def _annual_statement_count(
    connection: sqlite3.Connection,
    market: str,
    ticker: str,
) -> int:
    """Return number of annual statements available for valuation evidence."""
    try:
        exists=connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='financial_statements'"
        ).fetchone()
        if not exists:
            return 0
        row=connection.execute(
            """SELECT COUNT(*)
               FROM financial_statements
               WHERE UPPER(market)=UPPER(?)
                 AND UPPER(ticker)=UPPER(?)
                 AND UPPER(period_type)='ANNUAL'""",
            (market,ticker),
        ).fetchone()
        return max(0,int(row[0] or 0)) if row else 0
    except (sqlite3.OperationalError,TypeError,ValueError):
        return 0


def _rerating_target(
    current: float,
    raw_target: float,
    annual_count: int,
) -> tuple[float,float]:
    """Blend upward sector re-rating with the current multiple.

    Full upward convergence requires evidence from several annual statements.
    Downward calibration remains untouched because it is already conservative.
    """
    if raw_target<=current:
        return raw_target,1.0
    if annual_count>=3:
        convergence=1.0
    elif annual_count==2:
        convergence=0.75
    elif annual_count==1:
        convergence=0.55
    else:
        convergence=0.35
    target=current+(raw_target-current)*convergence
    return target,convergence



def _adaptive_sector_target_rc181i(
    current: float,
    raw_target: float,
    annual_count: int,
) -> tuple[float, float]:
    """Use a broad sector multiple as an anchor, not a forced destination.

    The calibration is symmetric: it limits both aggressive re-rating
    and aggressive de-rating. More annual reports increase trust in
    the broad sector anchor, but never to 100%.
    """
    try:
        current = float(current)
        raw_target = float(raw_target)
    except (TypeError, ValueError):
        return raw_target, 0.0

    if current <= 0 or raw_target <= 0:
        return raw_target, 0.0

    count = max(0, int(annual_count or 0))
    if count >= 4:
        convergence = 0.55
    elif count == 3:
        convergence = 0.50
    elif count == 2:
        convergence = 0.40
    elif count == 1:
        convergence = 0.30
    else:
        convergence = 0.20

    target = current + (raw_target - current) * convergence
    return target, convergence


def _models(
    row: dict[str, Any],
    price: float,
    *,
    annual_statement_count: int = 0,
) -> tuple[list[dict[str, Any]], list[str]]:
    models=[]; warnings=[]
    pe=_number(row.get('pe')); pb=_number(row.get('pb')); ev=_number(row.get('ev_ebitda'))
    growth=_number(row.get('earnings_growth')); roe=_number(row.get('roe')); fcf=_number(row.get('free_cash_flow')); cap=_number(row.get('market_cap'))
    sector=str(row.get('sector') or '').strip(); profile=_sector_profile(row)
    growth_adj=max(-2.0,min(3.0,(growth or 0)/8.0)); roe_adj=max(-0.25,min(0.50,((roe or 0)-10.0)/25.0))
    rerating_used=False
    if pe and pe>0:
        raw_target=max(5.0,min(24.0,profile['pe']+growth_adj))
        target,convergence=_adaptive_sector_target_rc181i(pe,raw_target,annual_statement_count)
        rerating_used=rerating_used or convergence<1.0
        guard=f' · kalibracja sektora {convergence*100:.0f}% ({annual_statement_count} roczne raporty)'
        models.append({'model':'EARNINGS_MULTIPLE','label':'Mnożnik zysków','fair_value':round(price*target/pe,2),'weight':35,'details':f'P/E {pe:.2f} → docelowe {target:.2f} · sektor {sector or "DEFAULT"}{guard}'})
    if pb and pb>0:
        raw_target=max(0.6,min(4.0,profile['pb']+roe_adj))
        target,convergence=_adaptive_sector_target_rc181i(pb,raw_target,annual_statement_count)
        rerating_used=rerating_used or convergence<1.0
        guard=f' · kalibracja sektora {convergence*100:.0f}% ({annual_statement_count} roczne raporty)'
        models.append({'model':'BOOK_VALUE','label':'Wartość księgowa','fair_value':round(price*target/pb,2),'weight':20,'details':f'P/BV {pb:.2f} → docelowe {target:.2f} · sektor {sector or "DEFAULT"}{guard}'})
    if ev and ev>0:
        raw_target=max(4.0,min(14.0,profile['ev']+growth_adj*0.40))
        target,convergence=_adaptive_sector_target_rc181i(ev,raw_target,annual_statement_count)
        rerating_used=rerating_used or convergence<1.0
        guard=f' · kalibracja sektora {convergence*100:.0f}% ({annual_statement_count} roczne raporty)'
        models.append({'model':'EV_EBITDA','label':'EV/EBITDA','fair_value':round(price*target/ev,2),'weight':25,'details':f'EV/EBITDA {ev:.2f} → docelowe {target:.2f} · sektor {sector or "DEFAULT"}{guard}'})
    if rerating_used:
        warnings.append(
            f'[CALIBRATION] Szeroki profil sektorowy jest tylko kotwicą; '
            f'zastosowano częściową, symetryczną konwergencję '
            f'({annual_statement_count} roczne raporty Financial Statements).'
        )
    if fcf and cap and cap>0 and fcf>0:
        yield_now=fcf/cap; target_yield=profile['fcf_yield']
        models.append({'model':'FCF_YIELD','label':'Rentowność FCF','fair_value':round(price*yield_now/target_yield,2),'weight':20,'details':f'FCF yield {yield_now*100:.1f}% → docelowe {target_yield*100:.1f}% · sektor {sector or "DEFAULT"}'})
    if not models: warnings.append('Za mało danych do wiarygodnej wyceny.')
    return models,warnings

def _median(values: list[float]) -> float | None:
    ordered=sorted(float(value) for value in values if value is not None and value>0)
    if not ordered:
        return None
    middle=len(ordered)//2
    if len(ordered)%2:
        return ordered[middle]
    return (ordered[middle-1]+ordered[middle])/2.0


def _annual_fcf_values(
    connection: sqlite3.Connection,
    market: str,
    ticker: str,
    *,
    limit: int = 4,
) -> list[float]:
    """Return positive annual FCF history when Financial Statements exists."""
    try:
        exists=connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='financial_statements'"
        ).fetchone()
        if not exists:
            return []
        rows=connection.execute(
            """SELECT free_cash_flow
               FROM financial_statements
               WHERE UPPER(market)=UPPER(?)
                 AND UPPER(ticker)=UPPER(?)
                 AND UPPER(period_type)='ANNUAL'
                 AND free_cash_flow IS NOT NULL
               ORDER BY period_end DESC
               LIMIT ?""",
            (market,ticker,max(1,int(limit))),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    values=[]
    for row in rows:
        value=_number(row[0])
        if value is not None and value>0:
            values.append(value)
    return values


def _apply_model_safety(
    connection: sqlite3.Connection,
    *,
    market: str,
    ticker: str,
    row: dict[str, Any],
    price: float,
    models: list[dict[str, Any]],
    warnings: list[str],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Protect Fair Value aggregation from unreliable model outliers.

    Safety changes only model eligibility/weight. It never writes Watchlist,
    orders or trading state and does not impose a hard cap versus market price.
    """
    safe=[dict(model) for model in models]
    result_warnings=list(warnings)

    anchors={
        item.get('model'):_number(item.get('fair_value'))
        for item in safe
        if item.get('model') in {'EARNINGS_MULTIPLE','BOOK_VALUE','EV_EBITDA'}
    }
    anchor_median=_median([value for value in anchors.values() if value is not None])

    fcf=_number(row.get('free_cash_flow'))
    cap=_number(row.get('market_cap'))
    fcf_yield=(fcf/cap) if fcf is not None and cap is not None and fcf>0 and cap>0 else None
    annual_fcf=_annual_fcf_values(connection,market,ticker)
    debt_to_equity=_number(row.get('debt_to_equity'))

    filtered=[]
    for item in safe:
        model=str(item.get('model') or '')
        value=_number(item.get('fair_value'))
        weight=max(0,int(round(_number(item.get('weight')) or 0)))
        details=str(item.get('details') or '')

        if model=='FCF_YIELD' and fcf_yield is not None:
            if fcf_yield>0.25:
                history_note=(
                    f'; historia roczna: {len(annual_fcf)} raporty'
                    if annual_fcf else '; brak potwierdzenia w rocznych Financial Statements'
                )
                result_warnings.append(
                    f'[SAFETY] {market.upper()}:{ticker.upper()} FCF yield '
                    f'{fcf_yield*100:.1f}% jest ekstremalny{history_note}; '
                    'model FCF Yield pominięto w agregacji.'
                )
                continue
            if fcf_yield>0.15:
                weight=max(1,int(round(weight*0.25)))
                details += ' · safety: ekstremalny FCF yield, waga 25%'
                result_warnings.append(
                    f'[SAFETY] FCF yield {fcf_yield*100:.1f}% — obniżono wagę modelu FCF Yield.'
                )

        if model=='DCF' and value is not None and anchor_median is not None:
            stressed_cashflow=fcf_yield is not None and fcf_yield>0.20
            stressed_debt=debt_to_equity is not None and debt_to_equity>300
            if value>anchor_median*3.0 and (stressed_cashflow or stressed_debt):
                reasons=[]
                if stressed_cashflow:
                    reasons.append(f'FCF yield {fcf_yield*100:.1f}%')
                if stressed_debt:
                    reasons.append(f'D/E {debt_to_equity:.1f}%')
                result_warnings.append(
                    f'[SAFETY] DCF {value:.2f} jest >3× mediany metod mnożnikowych '
                    f'({anchor_median:.2f}) przy {", ".join(reasons)}; model DCF pominięto.'
                )
                continue

        if model=='COMPARABLES' and any(
            'median rynku' in str(warning).lower() or 'mediany rynku' in str(warning).lower()
            for warning in result_warnings
        ):
            weight=max(1,int(round(weight*0.50)))
            details += ' · safety: fallback do rynku, waga 50%'
            result_warnings.append(
                '[SAFETY] Comparables używa fallbacku do całego rynku — obniżono wagę o 50%.'
            )

        if (
            model not in {'EARNINGS_MULTIPLE','BOOK_VALUE','EV_EBITDA'}
            and value is not None
            and anchor_median is not None
            and value>anchor_median*4.0
        ):
            weight=max(1,int(round(weight*0.25)))
            details += ' · safety: outlier >4× mediany anchorów, waga 25%'
            result_warnings.append(
                f'[SAFETY] {model} {value:.2f} jest >4× mediany metod mnożnikowych '
                f'({anchor_median:.2f}); dodatkowo obniżono wagę modelu.'
            )

        item['weight']=weight
        item['details']=details
        filtered.append(item)

    return filtered,result_warnings


def _apply_data_quality_confidence_guard(
    confidence: int,
    *,
    annual_statement_count: int,
    warnings: list[str],
) -> tuple[int,list[str]]:
    """Cap confidence by evidence quality without changing Fair Value.

    Model agreement is not the same as data quality.  High confidence requires
    several annual Financial Statements; a market-wide Comparables fallback is
    treated as weaker evidence even when model dispersion is small.
    """
    count=max(0,int(annual_statement_count or 0))
    if count>=3:
        history_cap=95
    elif count==2:
        history_cap=82
    elif count==1:
        history_cap=70
    else:
        history_cap=60

    result_warnings=list(warnings)
    cap=history_cap
    reasons=[]
    if count<3:
        reasons.append(f'{count} roczne raporty Financial Statements')

    market_fallback=any(
        'median rynku' in str(item).lower()
        or 'mediany rynku' in str(item).lower()
        for item in result_warnings
    )
    if market_fallback:
        cap=min(cap,70)
        reasons.append('Comparables oparte na medianie całego rynku')

    guarded=max(20,min(int(confidence),cap))
    if guarded<int(confidence):
        reason='; '.join(reasons) if reasons else 'ograniczona jakość danych'
        result_warnings.append(
            f'[CONFIDENCE] {reason}; confidence ograniczono do {guarded}%.'
        )
    return guarded,result_warnings

def create_proposal(connection: sqlite3.Connection, *, market: str, ticker: str) -> dict[str, Any]:
    _ensure_tables(connection)
    row=_fundamental(connection,market,ticker)
    price=_latest_price(connection, market, ticker)
    if not price or price<=0:
        raise ValueError(f"Brak aktualnego kursu dla {market}:{ticker}.")
    annual_statement_count=_annual_statement_count(connection,market,ticker)
    models,warnings=_models(
        row,price,annual_statement_count=annual_statement_count,
    )
    try:
        dcf=dcf_valuation(connection,market=market,ticker=ticker)
        dcf_value=_number(dcf.get('intrinsic_value_per_share'))
        if dcf_value and dcf_value>0:
            assumptions=dcf.get('assumptions') or {}
            models.append({
                'model':'DCF',
                'label':'DCF',
                'fair_value':round(dcf_value,2),
                'weight':35,
                'details':(
                    f"FCF {dcf.get('base_free_cash_flow',0):.2f}; "
                    f"wzrost {assumptions.get('forecast_growth_pct',0):.2f}%; "
                    f"WACC {assumptions.get('wacc_pct',0):.2f}%; "
                    f"terminal {assumptions.get('terminal_growth_pct',0):.2f}%"
                ),
            })
            warnings.extend(dcf.get('warnings') or [])
        else:
            warnings.append('DCF: brak wartości na akcję — sprawdź liczbę akcji lub market cap.')
    except (ValueError, sqlite3.OperationalError) as exc:
        # DCF jest modelem opcjonalnym. Historyczne/minimalne schematy
        # używane przez Fair Value mogą nie mieć jeszcze financial_statements.
        # W takim przypadku zachowujemy pełną kompatybilność legacy i po prostu
        # pomijamy DCF zamiast przerywać tworzenie propozycji.
        warnings.append(f'DCF: pominięto ({exc})')
    try:
        comparable=comparable_valuation(connection,market=market,ticker=ticker)
        comparable_value=_number(comparable.get('base_value'))
        if comparable_value and comparable_value>0:
            models.append({
                'model':'COMPARABLES',
                'label':'Comparable Valuation',
                'fair_value':round(comparable_value,2),
                'weight':30,
                'details':(
                    f"Bear {comparable.get('bear_value',0):.2f}; "
                    f"Base {comparable_value:.2f}; "
                    f"Bull {comparable.get('bull_value',0):.2f}; "
                    f"confidence {comparable.get('confidence_score',0)}%"
                ),
            })
            warnings.extend(comparable.get('warnings') or [])
        else:
            warnings.append('Comparables: brak wiarygodnej wartości bazowej.')
    except (ValueError, sqlite3.OperationalError) as exc:
        warnings.append(f'Comparables: pominięto ({exc})')
    models,warnings=_apply_model_safety(
        connection,market=market,ticker=ticker,row=row,price=price,
        models=models,warnings=warnings,
    )
    models, warnings, reliability_meta = _apply_fair_value_reliability_guard_rc181h(
        models, warnings, price
    )
    valid=[m for m in models if m['fair_value']>0 and m.get('weight',0)>0]
    if not valid:
        raise ValueError('Nie można wyliczyć Fair Value z dostępnych danych.')
    weight=sum(m['weight'] for m in valid)
    fv=sum(m['fair_value']*m['weight'] for m in valid)/weight
    spread=(max(m['fair_value'] for m in valid)-min(m['fair_value'] for m in valid))/fv if len(valid)>1 else .35
    safety_penalty=sum(8 for item in warnings if str(item).startswith('[SAFETY]'))
    confidence=max(20,min(95,35+len(valid)*15-int(spread*30)-safety_penalty))
    confidence,warnings=_apply_data_quality_confidence_guard(
        confidence,annual_statement_count=annual_statement_count,warnings=warnings,
    )
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    confidence = max(
        0,
        min(
            95,
            int(round(confidence - reliability_meta.get("confidence_penalty", 0))),
        ),
    )
    cur=connection.execute("""INSERT INTO fair_value_proposals(market,ticker,currency,current_price,proposed_fair_value,confidence_score,status,models_json,warnings_json,fundamentals_updated_at,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
        (market.upper(),ticker.upper(),str(row.get('currency') or ''),price,round(fv,2),confidence,'PENDING',json.dumps(valid,ensure_ascii=False),json.dumps(warnings,ensure_ascii=False),str(row.get('updated_at') or ''),now))
    pid=int(cur.lastrowid); connection.execute("INSERT INTO fair_value_history(proposal_id,market,ticker,action,fair_value,created_at,note) VALUES(?,?,?,?,?,?,?)",(pid,market.upper(),ticker.upper(),'PROPOSED',round(fv,2),now,'')); connection.commit()
    return get_proposal(connection,pid)


def _proposal_quality_fields(row: dict[str, Any]) -> dict[str, Any]:
    values=sorted(float(item.get('fair_value')) for item in (row.get('models') or []) if _number(item.get('fair_value')) is not None and float(item.get('fair_value'))>0)
    confidence=int(row.get('confidence_score') or 0); label='HIGH' if confidence>=75 else 'MEDIUM' if confidence>=55 else 'LOW'
    if not values: return {'fair_value_low':None,'fair_value_high':None,'confidence_label':label,'model_dispersion_pct':None}
    def pct(f):
        if len(values)==1: return values[0]
        pos=(len(values)-1)*f; lo=int(math.floor(pos)); hi=int(math.ceil(pos))
        return values[lo] if lo==hi else values[lo]*(hi-pos)+values[hi]*(pos-lo)
    low=pct(.25); high=pct(.75); base=_number(row.get('proposed_fair_value'))
    dispersion=((max(values)-min(values))/base*100.0) if base and base>0 and len(values)>1 else 0.0
    return {'fair_value_low':round(low,2),'fair_value_high':round(high,2),'confidence_label':label,'model_dispersion_pct':round(dispersion,1)}


def _decode(row: dict[str,Any]) -> dict[str,Any]:
    row['models']=json.loads(row.pop('models_json') or '[]'); row['warnings']=json.loads(row.pop('warnings_json') or '[]')
    row.update(_proposal_quality_fields(row))
    return row


def get_proposal(connection: sqlite3.Connection, proposal_id: int) -> dict[str,Any]:
    _ensure_tables(connection)
    row=connection.execute('SELECT * FROM fair_value_proposals WHERE id=?',(proposal_id,)).fetchone()
    if row is None: raise ValueError('Nie znaleziono propozycji Fair Value.')
    return _decode(dict(row))


def list_proposals(connection: sqlite3.Connection, status: str='') -> dict[str,Any]:
    _ensure_tables(connection)
    sql='SELECT * FROM fair_value_proposals'; params=[]
    if status: sql+=' WHERE status=?'; params.append(status.upper())
    sql+=' ORDER BY created_at DESC,id DESC'
    items=[_decode(dict(r)) for r in connection.execute(sql,params).fetchall()]
    return {'total':len(items),'items':items}


def review_proposal(connection: sqlite3.Connection, proposal_id: int, *, action: str, note: str='') -> dict[str,Any]:
    proposal=get_proposal(connection,proposal_id)
    if proposal['status']!='PENDING': raise ValueError('Propozycja została już zweryfikowana.')
    action=action.upper()
    if action not in {'APPROVE','REJECT'}: raise ValueError('Nieprawidłowa decyzja weryfikacyjna.')
    status='APPROVED' if action=='APPROVE' else 'REJECTED'; now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    connection.execute('UPDATE fair_value_proposals SET status=?,reviewed_at=?,review_note=? WHERE id=?',(status,now,note,proposal_id))
    if status=='APPROVED':
        connection.execute("UPDATE watchlist SET fair_value=?, fair_value_source='VALUATION_ENGINE' WHERE UPPER(market)=UPPER(?) AND UPPER(ticker)=UPPER(?)",(proposal['proposed_fair_value'],proposal['market'],proposal['ticker']))
    connection.execute('INSERT INTO fair_value_history(proposal_id,market,ticker,action,fair_value,created_at,note) VALUES(?,?,?,?,?,?,?)',(proposal_id,proposal['market'],proposal['ticker'],status,proposal['proposed_fair_value'],now,note))
    connection.commit(); return get_proposal(connection,proposal_id)


def history(connection: sqlite3.Connection, market: str='', ticker: str='') -> dict[str,Any]:
    _ensure_tables(connection); sql='SELECT * FROM fair_value_history WHERE 1=1'; params=[]
    if market: sql+=' AND UPPER(market)=UPPER(?)'; params.append(market)
    if ticker: sql+=' AND UPPER(ticker)=UPPER(?)'; params.append(ticker)
    sql+=' ORDER BY created_at DESC,id DESC'
    items=[dict(r) for r in connection.execute(sql,params).fetchall()]
    return {'total':len(items),'items':items}


def proposal_state(connection: sqlite3.Connection) -> dict[tuple[str, str], dict[str, Any]]:
    _ensure_tables(connection)
    rows=connection.execute(
        """SELECT p.* FROM fair_value_proposals p
        JOIN (SELECT market,ticker,MAX(id) id FROM fair_value_proposals GROUP BY market,ticker) latest
          ON latest.id=p.id"""
    ).fetchall()
    return {(str(r["market"]).upper(),str(r["ticker"]).upper()):_decode(dict(r)) for r in rows}


def create_batch(connection: sqlite3.Connection, *, mode: str = "MISSING") -> dict[str, Any]:
    mode=str(mode or "MISSING").upper()
    if mode not in {"ALL","MISSING"}:
        raise ValueError("Nieprawidłowy tryb wyliczania Fair Value.")
    _ensure_tables(connection)
    latest=proposal_state(connection)
    rows=connection.execute(
        """SELECT market,ticker FROM fundamentals
        WHERE COALESCE(ticker,'')<>''
        GROUP BY UPPER(market),UPPER(ticker)
        ORDER BY UPPER(market),UPPER(ticker)"""
    ).fetchall()
    created=[]; skipped=[]; failed=[]
    for row in rows:
        market=str(row["market"] or "").upper(); ticker=str(row["ticker"] or "").upper()
        previous=latest.get((market,ticker))
        if mode=="MISSING" and previous is not None:
            skipped.append({"market":market,"ticker":ticker,"reason":"Propozycja już istnieje."})
            continue
        try:
            created.append(create_proposal(connection,market=market,ticker=ticker))
        except ValueError as exc:
            failed.append({"market":market,"ticker":ticker,"reason":str(exc)})
    return {
        "mode":mode,"total":len(rows),"created_count":len(created),
        "skipped_count":len(skipped),"failed_count":len(failed),
        "created":created,"skipped":skipped,"failed":failed,
        "finished_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
