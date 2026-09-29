from __future__ import annotations

from datetime import date, datetime, timedelta
from html.parser import HTMLParser
import re
import sqlite3
import unicodedata
from typing import Callable, Any
from urllib.parse import urljoin, quote
from urllib.request import Request, urlopen

from app.services.report_metric_overrides import save_report_metric_override

_BANKIER_BASE = "https://www.bankier.pl"
_HIGH_PRIORITY_SOURCES = {
    "BANKIER_PAP_FINAL",
    "BANKIER_PAP_CONFIRMED_RESULT",
    "OFFICIAL_REPORT",
}
_MONTH_LABELS = {3: "mar", 6: "cze", 9: "wrz", 12: "gru"}
_METRIC_LABELS = {
    "revenue": (
        "przychody z podstawowej działalności operacyjnej",
        "przychody ze sprzedaży",
        "przychody",
    ),
    "ebitda": ("ebitda",),
    "ebit": (
        "zysk/strata z działalności operacyjnej",
        "zysk z działalności operacyjnej",
        "wynik operacyjny",
        "ebit",
    ),
    "net_income": (
        "zysk/strata netto udziałowców jednostki dominującej",
        "zysk netto udziałowców jednostki dominującej",
        "wynik netto przypadający akcjonariuszom jednostki dominującej",
        "zysk/strata netto",
        "zysk netto",
    ),
    "eps": ("zysk na akcję", "zysk na jedną akcję", "eps"),
}


def _default_fetch(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/152 Safari/537.36 Inwestor/5.0"
            )
        },
    )
    with urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def _ascii(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(ch for ch in value if not unicodedata.combining(ch))


def _norm(value: str) -> str:
    value = _ascii(value).lower().replace("\xa0", " ")
    return " ".join(value.split())


def expected_period_end(event_date: str) -> str:
    day = datetime.strptime(str(event_date), "%Y-%m-%d").date()
    year = day.year
    if day.month <= 3:
        return f"{year - 1:04d}-12-31"
    if day.month <= 6:
        return f"{year:04d}-03-31"
    if day.month <= 9:
        return f"{year:04d}-06-30"
    return f"{year:04d}-09-30"


def _period_label(period_end: str) -> str:
    day = datetime.strptime(period_end, "%Y-%m-%d").date()
    return f"{_MONTH_LABELS[day.month]} {day.year}"


def _quarter_number(period_end: str) -> int:
    return {3: 1, 6: 2, 9: 3, 12: 4}[int(period_end[5:7])]


def _quarter_cues(period_end: str) -> tuple[str, ...]:
    q = _quarter_number(period_end)
    roman = {1: "i", 2: "ii", 3: "iii", 4: "iv"}[q]
    word = {1: "pierwszym", 2: "drugim", 3: "trzecim", 4: "czwartym"}[q]
    year = period_end[:4]
    return (
        f"{roman} kwartale {year}",
        f"{roman} kwartale",
        f"{roman} kw. {year}",
        f"{roman} kw.",
        f"{word} kwartale {year}",
        f"{word} kwartale",
    )


def _bankier_symbol(*, ticker: str, publication_title: str) -> str:
    # FIX4: prefer the GPW ticker. Building a symbol from the issuer prefix can
    # turn e.g. "VOTUM S.A." into the invalid "VOTUMSA".
    ticker_candidate = re.sub(r"[^A-Z0-9]", "", _ascii(ticker).upper())
    if 1 <= len(ticker_candidate) <= 20:
        return ticker_candidate

    # Compatibility fallback for malformed/missing ticker values.
    prefix = str(publication_title or "").split(":", 1)[0].strip().upper()
    return re.sub(r"[^A-Z0-9]", "", _ascii(prefix).upper())


class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self._depth = 0
        self._rows = None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table":
            self._depth += 1
            if self._depth == 1:
                self._rows = []
        elif self._depth and tag == "tr":
            self._row = []
        elif self._depth and tag in {"td", "th"}:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if self._depth and tag in {"td", "th"} and self._cell is not None:
            if self._row is not None:
                self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif self._depth and tag == "tr":
            if self._rows is not None and self._row:
                self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._depth:
            if self._depth == 1 and self._rows is not None:
                self.tables.append(self._rows)
                self._rows = None
            self._depth -= 1


class _LinkTextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(str(href))

    def handle_data(self, data):
        if data:
            self.parts.append(data)

    @property
    def text(self):
        return " ".join(" ".join(self.parts).split())


def _parse_number(value: str) -> float | None:
    raw = str(value or "").replace("\xa0", " ").strip()
    if not raw or raw in {"--", "-- --", "-", "—"}:
        return None
    raw = raw.replace(" ", "")
    if "," in raw and "." in raw:
        raw = raw.replace(".", "").replace(",", ".")
    elif "," in raw:
        raw = raw.replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def _row_metric(label: str) -> str | None:
    normalized = _norm(label)
    for metric in ("net_income", "revenue", "ebitda", "ebit", "eps"):
        for alias in _METRIC_LABELS[metric]:
            alias_n = _norm(alias)
            if normalized == alias_n or normalized.startswith(alias_n + " "):
                if metric == "ebit" and "ebitda" in normalized:
                    continue
                return metric
    return None


def extract_bankier_quarterly_table_metrics(html: str, *, period_end: str) -> dict[str, float]:
    parser = _TableParser()
    parser.feed(str(html or ""))
    target = _norm(_period_label(period_end))
    result = {}

    for table in parser.tables:
        target_index = None
        for row in table:
            for idx, cell in enumerate(row):
                if _norm(cell).startswith(target):
                    target_index = idx
                    break
            if target_index is not None:
                break
        if target_index is None:
            continue

        for row in table:
            if not row or len(row) <= target_index:
                continue
            metric = _row_metric(row[0])
            if not metric or metric in result:
                continue
            value = _parse_number(row[target_index])
            if value is None:
                continue
            result[metric] = value if metric == "eps" else value * 1000.0

    return result


_AMOUNT_RE = r"([-+]?\d[\d\s\u00a0]*(?:[.,]\d+)?)\s*(mld|mln|tys)\.?\s*(?:z[lł]|pln)\b"


def _amount_to_value(number: str, unit: str) -> float:
    raw = number.replace("\xa0", " ").replace(" ", "").replace(".", "").replace(",", ".")
    return float(raw) * {"tys": 1e3, "mln": 1e6, "mld": 1e9}[unit.lower()]


def _sentence_metric_value(sentence: str, metric: str) -> float | None:
    s = _norm(sentence)
    labels = {
        "revenue": r"(?:przychody(?:\s+ze\s+sprzedazy)?|sprzedaz)",
        "ebitda": r"\bebitda\b",
        "ebit": r"(?:\bebit\b|zysk\s+operacyjny|wynik\s+operacyjny)",
        "net_income": r"(?:zysk(?:u)?\s+netto|wynik(?:u)?\s+netto)",
    }
    label_pattern = labels[metric]
    label_matches = list(re.finditer(label_pattern, s, re.I))
    if not label_matches:
        return None

    amount_matches = list(re.finditer(_AMOUNT_RE, s, re.I))
    if not amount_matches:
        return None

    other_patterns = [
        pattern
        for name, pattern in labels.items()
        if name != metric
    ]

    candidates = []
    for label_match in label_matches:
        for amount_match in amount_matches:
            if amount_match.end() <= label_match.start():
                between = s[amount_match.end():label_match.start()]
                distance = label_match.start() - amount_match.end()
            elif amount_match.start() >= label_match.end():
                between = s[label_match.end():amount_match.start()]
                distance = amount_match.start() - label_match.end()
            else:
                between = ""
                distance = 0

            if any(re.search(pattern, between, re.I) for pattern in other_patterns):
                continue

            candidates.append((distance, amount_match))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])
    best = candidates[0][1]

    try:
        return _amount_to_value(best.group(1), best.group(2))
    except (TypeError, ValueError):
        return None

def _published_at_from_text(text: str) -> str:
    for pattern, fmt in (
        (r"\b(20\d{2}-\d{2}-\d{2})\s+([0-2]\d:[0-5]\d)\b", "%Y-%m-%d"),
        (r"\b(\d{2}\.\d{2}\.20\d{2})\s+([0-2]\d:[0-5]\d)\b", "%d.%m.%Y"),
    ):
        match = re.search(pattern, text)
        if match:
            day = datetime.strptime(match.group(1), fmt).date().isoformat()
            return f"{day}T{match.group(2)}:00"
    return ""


def _protect_financial_abbreviations(text: str) -> str:
    replacements = (
        (r"\bj\.\s*d\.", "jd"),
        (r"\bj\.\s*d\b", "jd"),
        (r"\btj\.", "tj"),
        (r"\bm\.\s*in\.", "m in"),
        (r"\br\.", "r"),
    )
    result = text
    for pattern, replacement in replacements:
        result = re.sub(pattern, replacement, result, flags=re.I)
    return result

def extract_bankier_result_article_metrics(html: str, *, period_end: str) -> tuple[dict[str, float], str]:
    parser = _LinkTextParser()
    parser.feed(str(html or ""))
    text = parser.text
    cues = tuple(_norm(cue) for cue in _quarter_cues(period_end))
    result = {}
    text = _protect_financial_abbreviations(text)
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        sentence_n = _norm(sentence)
        if not any(cue in sentence_n for cue in cues):
            continue
        for metric in ("revenue", "ebitda", "ebit", "net_income"):
            if metric in result:
                continue
            value = _sentence_metric_value(sentence, metric)
            if value is not None:
                result[metric] = value
    return result, _published_at_from_text(text)


def _company_tokens(company_name: str) -> list[str]:
    stop = {"sa", "spolka", "akcyjna", "grupa", "polska", "poland", "holding", "group"}
    return [
        t for t in re.findall(r"[a-z0-9]+", _norm(company_name))
        if len(t) >= 4 and t not in stop
    ]


def _extract_article_links(html: str) -> list[str]:
    parser = _LinkTextParser()
    parser.feed(str(html or ""))
    result, seen = [], set()
    for href in parser.links:
        url = urljoin(_BANKIER_BASE, href)
        if "/wiadomosc/" not in url or not url.endswith(".html") or url in seen:
            continue
        seen.add(url)
        result.append(url)
    return result




# OPM_EAH_FIX1_TRUE_H1
def _half_year_title(title: str) -> bool:
    n = _norm(title)
    return bool(
        (re.search(r"\bpsr\b", n, re.I) or re.search(r"\bps\s*/\s*\d{4}\b", n, re.I))
        or "formularz raportu polrocznego" in n
        or re.search(r"\bp\s*/\s*20\d{2}\b", n, re.I)
    )


def _h1_row_metric(label: str) -> str | None:
    # Real Bankier labels often contain one or more Roman-number prefixes.
    # _norm() intentionally preserves Polish ł, while this H1 classifier uses
    # ASCII matching tokens. Normalize ł locally instead of changing global
    # _norm() semantics used elsewhere in the application.
    n = _norm(label).replace("ł", "l").replace("Ł", "l")
    n = re.sub(r"^(?:[ivxlcdm]+[.]\s*)+", "", n, flags=re.I).strip()

    # Prefer semantic recognition over exact spelling.  This is deliberately
    # narrow enough not to confuse cash-flow rows with EBIT.
    if (
        "przeplywy pieniezne" in n
        and "dzialalnosci operacyjnej" in n
    ):
        return "operating_cash_flow"

    if "ebitda" in n:
        return "ebitda"

    if (
        ("zysk" in n or "strata" in n)
        and "dzialalnosci operacyjnej" in n
        and "przeplywy pieniezne" not in n
    ):
        return "ebit"

    if (
        ("zysk" in n or "strata" in n)
        and "netto" in n
        and "na jedna akcje" not in n
        and "na akcje" not in n
    ):
        return "net_income"

    if (
        ("zysk" in n or "strata" in n or "eps" in n)
        and ("na jedna akcje" in n or "na akcje" in n or n == "eps")
    ):
        return "eps"

    if "przychody" in n:
        return "revenue"

    return None


def _h1_table_scale(flat: str) -> float:
    if ("w tys." in flat or "w tys " in flat or "w tysiacach" in flat) and "pln" in flat:
        return 1000.0
    return 1.0


def _h1_effective_table_scale(table, flat: str) -> float:
    # Keep the declared scale by default. Suppress x1000 only when a
    # four-column PLN/EUR layout gives two plausible FX cross-checks and
    # the PLN revenue cells are already in full-unit magnitude.
    declared = _h1_table_scale(flat)
    if declared != 1000.0:
        return declared

    for row in table:
        label_idx = None
        metric = None
        for idx, cell in enumerate(row):
            candidate = _h1_row_metric(cell)
            if candidate:
                label_idx = idx
                metric = candidate
                break

        if metric != "revenue" or label_idx is None:
            continue

        values = []
        for cell in row[label_idx + 1:]:
            value = _parse_number(cell)
            if value is not None:
                values.append(abs(float(value)))

        if len(values) < 4:
            return declared

        pln_current, pln_prior, eur_current, eur_prior = values[:4]
        ratios = []
        if eur_current > 0:
            ratios.append(pln_current / eur_current)
        if eur_prior > 0:
            ratios.append(pln_prior / eur_prior)

        plausible_fx = len(ratios) == 2 and all(2.0 <= ratio <= 8.0 for ratio in ratios)
        full_unit_magnitude = max(pln_current, pln_prior) >= 1_000_000.0

        if plausible_fx and full_unit_magnitude:
            return 1.0
        return declared

    return declared


def _h1_parse_rows(rows, *, multiplier: float):
    current = {}
    prior = {}

    for row in rows:
        if len(row) < 3:
            continue

        label_idx = None
        metric = None

        for idx, cell in enumerate(row):
            candidate = _h1_row_metric(cell)
            if candidate:
                label_idx = idx
                metric = candidate
                break

        if metric is None:
            continue

        values = []
        for cell in row[label_idx + 1:]:
            value = _parse_number(cell)
            if value is not None:
                values.append(value)

        if len(values) < 2 or metric in current:
            continue

        current[metric] = (
            float(values[0])
            if metric == "eps"
            else float(values[0]) * multiplier
        )
        prior[metric] = (
            float(values[1])
            if metric == "eps"
            else float(values[1]) * multiplier
        )

    return current, prior


def extract_bankier_half_year_metrics(
    html: str, *, period_end: str
) -> dict[str, dict[str, float]]:
    parser = _TableParser()
    parser.feed(str(html or ""))

    year = int(str(period_end)[:4])
    prior_year = year - 1
    current_end = f"{year:04d}-06-30"
    prior_end = f"{prior_year:04d}-06-30"
    best = None

    for table in parser.tables:
        flat = _norm(" ".join(cell for row in table for cell in row))

        if "wybrane dane finansowe" not in flat:
            continue
        if str(year) not in flat or str(prior_year) not in flat:
            continue
        if "pln" not in flat:
            continue

        multiplier = _h1_effective_table_scale(table, flat)

        consolidated_start = None
        standalone_start = None

        for idx, row in enumerate(table):
            row_text = _norm(" ".join(row))

            if "dane dotyczace skonsolidowanego sprawozdania finansowego" in row_text:
                consolidated_start = idx + 1

            if (
                consolidated_start is not None
                and "dane dotyczace jednostkowego sprawozdania finansowego" in row_text
            ):
                standalone_start = idx
                break

        if consolidated_start is not None:
            rows = table[consolidated_start:standalone_start]
            section_score = 20
        else:
            rows = table
            section_score = 10

        current, prior = _h1_parse_rows(rows, multiplier=multiplier)

        comparable = sum(
            key in current and key in prior
            for key in ("revenue", "ebitda", "ebit", "net_income")
        )

        if comparable < 2:
            continue

        candidate = {
            current_end: current,
            prior_end: prior,
        }

        candidate_score = section_score + comparable * 5 + len(current)

        if best is None or candidate_score > best[0]:
            best = (candidate_score, candidate)

    return {} if best is None else best[1]


def _save_half_year_sets(
    connection,
    *,
    ticker,
    event_date,
    source_url,
    source_published_at,
    sets,
):
    saved = []
    skipped = []

    for h1_period_end, metrics in sets.items():
        for metric, value in metrics.items():
            ok, reason = _save_candidate(
                connection,
                ticker=ticker,
                event_date=event_date,
                period_end=h1_period_end,
                metric=metric,
                value=value,
                source="OFFICIAL_REPORT",
                source_url=source_url,
                source_published_at=source_published_at,
            )

            if ok:
                saved.append((h1_period_end, metric))
            else:
                skipped.append((h1_period_end, metric, reason))

    return saved, skipped


def _existing_override(connection, ticker, event_date, period_end, metric):
    try:
        row = connection.execute(
            "SELECT value,source FROM report_metric_overrides "
            "WHERE UPPER(ticker)=UPPER(?) AND event_date=? AND period_end=? AND metric=?",
            (ticker, event_date, period_end, metric),
        ).fetchone()
    except sqlite3.Error:
        return None
    return None if row is None else (float(row[0]), str(row[1] or ""))


def _save_candidate(
    connection,
    *,
    ticker,
    event_date,
    period_end,
    metric,
    value,
    source,
    source_url,
    source_published_at,
):
    existing = _existing_override(connection, ticker, event_date, period_end, metric)
    if existing:
        old_value, old_source = existing
        if old_source in _HIGH_PRIORITY_SOURCES and source not in _HIGH_PRIORITY_SOURCES:
            return False, "existing_higher_priority"
        if old_source in _HIGH_PRIORITY_SOURCES and source in _HIGH_PRIORITY_SOURCES:
            tolerance = max(1.0, abs(old_value) * 0.005)
            if abs(old_value - float(value)) > tolerance:
                return False, "verified_value_conflict"

    save_report_metric_override(
        connection,
        ticker=ticker,
        event_date=event_date,
        period_end=period_end,
        metric=metric,
        value=float(value),
        currency="PLN",
        source=source,
        source_url=source_url,
        source_published_at=source_published_at,
        notes=(
            "RC1.5b3 automatic GPW report metric acquisition. "
            "Bankier/PAP article has priority; Bankier/Notoria quarterly table "
            "fills missing metrics. Yahoo remains fallback only."
        ),
    )
    return True, "saved"


def _article_candidates(fetch, symbol, company_name, event_date, period_end):
    profile_url = (
        "https://www.bankier.pl/inwestowanie/profile/quote.html?symbol="
        + quote(symbol)
    )
    try:
        profile_html = fetch(profile_url)
    except Exception:
        return []

    event_day = datetime.strptime(event_date, "%Y-%m-%d").date()
    company_tokens = _company_tokens(company_name)
    candidates = []
    for url in _extract_article_links(profile_html)[:12]:
        try:
            html = fetch(url)
        except Exception:
            continue
        parser = _LinkTextParser()
        parser.feed(html)
        text_n = _norm(parser.text)
        if company_tokens and not any(t in text_n for t in company_tokens):
            continue
        metrics, published_at = extract_bankier_result_article_metrics(
            html, period_end=period_end
        )
        if not metrics:
            continue
        if published_at:
            d = datetime.fromisoformat(published_at).date()
            if d < event_day - timedelta(days=2) or d > event_day + timedelta(days=2):
                continue
        candidates.append(
            {"url": url, "published_at": published_at, "metrics": metrics}
        )
    candidates.sort(
        key=lambda x: (len(x["metrics"]), x["published_at"] or ""),
        reverse=True,
    )
    return candidates


def refresh_gpw_official_report_metrics(
    connection: sqlite3.Connection,
    *,
    fetch: Callable[[str], str] | None = None,
    today: date | None = None,
    lookback_days: int = 21,
) -> dict[str, Any]:
    fetch = fetch or _default_fetch
    today = today or date.today()
    start_date = today - timedelta(days=max(0, int(lookback_days)))

    try:
        rows = connection.execute(
            "SELECT ticker,company_name,event_date,published_at,title,url,source "
            "FROM report_publications "
            "WHERE date(event_date) BETWEEN date(?) AND date(?) "
            "ORDER BY event_date,ticker",
            (start_date.isoformat(), today.isoformat()),
        ).fetchall()
    except sqlite3.Error as exc:
        return {
            "status": "skipped",
            "reason": "report_publications_unavailable",
            "processed": 0,
            "saved": 0,
            "items": [],
            "errors": [str(exc)],
        }

    cols = ("ticker", "company_name", "event_date", "published_at", "title", "url", "source")
    items, errors = [], []
    saved_total = 0

    for row in rows:
        pub = dict(zip(cols, row))
        ticker = str(pub["ticker"] or "").strip().upper()
        company_name = str(pub["company_name"] or "").strip()
        event_date = str(pub["event_date"] or "")
        period_end = expected_period_end(event_date)
        symbol = _bankier_symbol(
            ticker=ticker, publication_title=str(pub["title"] or "")
        )
        item = {
            "ticker": ticker,
            "event_date": event_date,
            "period_end": period_end,
            "bankier_symbol": symbol,
            "saved": 0,
            "metrics": [],
            "sources": [],
            "skipped": [],
        }

        # OPM_EAH_FIX1: official cumulative H1/H1 has priority over Q2 data.
        if _half_year_title(str(pub["title"] or "")) and str(pub["url"] or ""):
            try:
                h1_sets = extract_bankier_half_year_metrics(
                    fetch(str(pub["url"])), period_end=period_end
                )
                h1_saved, h1_skipped = _save_half_year_sets(
                    connection,
                    ticker=ticker,
                    event_date=event_date,
                    source_url=str(pub["url"] or ""),
                    source_published_at=str(pub["published_at"] or ""),
                    sets=h1_sets,
                )
                for h1_period_end, metric in h1_saved:
                    item["saved"] += 1
                    saved_total += 1
                    item["metrics"].append(metric)
                    if "OFFICIAL_REPORT" not in item["sources"]:
                        item["sources"].append("OFFICIAL_REPORT")
                for h1_period_end, metric, reason in h1_skipped:
                    item["skipped"].append({
                        "metric": metric,
                        "period_end": h1_period_end,
                        "reason": reason,
                    })
                if h1_sets:
                    item["half_year_periods"] = sorted(h1_sets)
            except Exception as exc:
                errors.append(f"{ticker}: official H1 table: {exc}")

        article_metrics = {}
        try:
            for candidate in _article_candidates(
                fetch, symbol, company_name, event_date, period_end
            ):
                for metric, value in candidate["metrics"].items():
                    article_metrics.setdefault(
                        metric,
                        {
                            "value": value,
                            "source": "BANKIER_PAP_RESULT_ARTICLE",
                            "url": candidate["url"],
                            "published_at": candidate["published_at"],
                        },
                    )
        except Exception as exc:
            errors.append(f"{ticker}: article discovery: {exc}")

        table_url = (
            f"https://www.bankier.pl/gielda/notowania/akcje/{quote(symbol)}"
            "/wyniki-finansowe/rachunek-zyskow-i-strat"
        )
        table_metrics = {}
        try:
            table_metrics = extract_bankier_quarterly_table_metrics(
                fetch(table_url), period_end=period_end
            )
        except Exception as exc:
            errors.append(f"{ticker}: quarterly table: {exc}")

        # FIX1: free-text PAP values must agree with a structured quarter.
        # Prefer Bankier/Notoria as reference; if that metric is unavailable
        # there, compare with the canonical quarterly Financial Statements row.
        canonical_values = {}
        try:
            canonical_row = connection.execute(
                "SELECT revenue,ebitda,ebit,net_income FROM financial_statements "
                "WHERE UPPER(TRIM(ticker))=UPPER(TRIM(?)) AND period_end=? "
                "AND period_type='QUARTERLY' ORDER BY id DESC LIMIT 1",
                (ticker, period_end),
            ).fetchone()
            if canonical_row is not None:
                names = ("revenue","ebitda","ebit","net_income")
                canonical_values = {
                    name: canonical_row[idx] for idx,name in enumerate(names)
                    if canonical_row[idx] is not None
                }
        except sqlite3.Error:
            canonical_values = {}

        candidates = {}
        for metric, payload in article_metrics.items():
            reference_value = table_metrics.get(metric)
            reference_source = "BANKIER_NOTORIA_QUARTERLY" if reference_value is not None else ""
            if reference_value is None and metric in canonical_values:
                reference_value = canonical_values[metric]
                reference_source = "CANONICAL_FINANCIAL_STATEMENT"
            if reference_value is not None:
                denominator = max(abs(float(reference_value)), 1.0)
                relative_difference = abs(float(payload["value"]) - float(reference_value)) / denominator
                if relative_difference > 0.35:
                    item["skipped"].append({
                        "metric": metric,
                        "reason": ("article_table_conflict"
                                   if reference_source == "BANKIER_NOTORIA_QUARTERLY"
                                   else "article_canonical_conflict"),
                        "article_value": float(payload["value"]),
                        "reference_value": float(reference_value),
                        "reference_source": reference_source,
                    })
                    continue
            candidates[metric] = payload

        for metric, value in table_metrics.items():
            candidates.setdefault(
                metric,
                {
                    "value": value,
                    "source": "BANKIER_NOTORIA_QUARTERLY",
                    "url": table_url,
                    "published_at": str(pub["published_at"] or ""),
                },
            )

        # OPM_EAH_FIX3_STALE_HALF_YEAR_FALLBACK_CLEANUP
        # Remove only stale automatic Q2/article values from genuine H1 periods.
        if item.get("half_year_periods"):
            h1_periods = tuple(str(p) for p in item["half_year_periods"])
            if h1_periods:
                marks = ",".join("?" for _ in h1_periods)
                connection.execute(
                    f"""
                    DELETE FROM report_metric_overrides
                    WHERE UPPER(ticker)=UPPER(?)
                      AND event_date=?
                      AND period_end IN ({marks})
                      AND source IN (
                          'BANKIER_NOTORIA_QUARTERLY',
                          'BANKIER_PAP_RESULT_ARTICLE'
                      )
                    """,
                    (ticker, event_date, *h1_periods),
                )

        for metric, payload in candidates.items():
            # Genuine H1/H1 is cumulative. Never fill a missing H1 metric with
            # Q2/Notoria or a result article (e.g. quarterly EBITDA in VOT H1).
            if (
                item.get("half_year_periods")
                and payload.get("source") != "OFFICIAL_REPORT"
            ):
                item["skipped"].append({
                    "metric": metric,
                    "reason": "half_year_official_only",
                    "source": payload.get("source"),
                })
                continue
            ok, reason = _save_candidate(
                connection,
                ticker=ticker,
                event_date=event_date,
                period_end=period_end,
                metric=metric,
                value=payload["value"],
                source=payload["source"],
                source_url=payload["url"],
                source_published_at=payload["published_at"],
            )
            if ok:
                item["saved"] += 1
                saved_total += 1
                item["metrics"].append(metric)
                if payload["source"] not in item["sources"]:
                    item["sources"].append(payload["source"])
            else:
                item["skipped"].append({"metric": metric, "reason": reason})

        items.append(item)

    connection.commit()
    return {
        "status": "success" if not errors else "partial",
        "processed": len(items),
        "saved": saved_total,
        "items": items,
        "errors": errors,
    }
