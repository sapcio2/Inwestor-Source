from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
import re
import sqlite3
from typing import Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

BANKIER_COMMUNICATIONS_URL = "https://www.bankier.pl/gielda/wiadomosci/komunikaty-spolek"

_REPORT_RE = re.compile(
    r"(wyniki\s+finansowe|raport\s+(kwartalny|półroczny|polroczny|roczny)|"
    r"\bQSr\b|\bPSr\b|"
    r"\bP\s*/\s*20\d{2}\s*:\s*formularz\s+raportu\s+p[oó]łrocznego\b)",
    re.IGNORECASE,
)
_DATE_RE = re.compile(r"(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})")
_ISO_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})")


@dataclass(frozen=True)
class ReportPublication:
    ticker: str
    company_name: str
    event_date: str
    published_at: str
    title: str
    url: str
    source: str = "BANKIER_ESPI"


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._parts = []

    def handle_data(self, data):
        if self._href is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._href is not None:
            text = " ".join(" ".join(self._parts).split())
            if text:
                self.links.append((text, self._href))
            self._href = None
            self._parts = []


def _normalize(value: str) -> str:
    value = str(value or "").upper()
    value = value.translate(str.maketrans("ĄĆĘŁŃÓŚŹŻ", "ACELNOSZZ"))
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", value).split())


def _watchlist_company_matches(title: str, ticker: str, company_name: str) -> bool:
    """Strict issuer match for broad watchlist fallback candidates."""
    issuer = str(title or "").split(":", 1)[0]
    issuer_words = set(re.findall(r"[A-Z0-9]+", _normalize(issuer)))
    issuer_compact = "".join(re.findall(r"[A-Z0-9]+", _normalize(issuer)))

    ticker_u = str(ticker or "").strip().upper()
    if ticker_u and ticker_u in issuer_words:
        return True

    legal_suffixes = {"SA", "S", "A", "PL", "PLC", "SE", "NV", "INC", "LTD"}
    company_core_words = re.findall(r"[A-Z0-9]+", _normalize(company_name))
    while company_core_words and company_core_words[-1] in legal_suffixes:
        company_core_words.pop()
    company_core_compact = "".join(company_core_words)

    # ATG FIX1: exact compact issuer/company match.
    # GPW MATCHER FIX2A: the full ordered core also preserves short identity
    # words such as CI, so CI GAMES cannot collapse to the generic token GAMES.
    if len(company_core_compact) >= 4 and issuer_compact == company_core_compact:
        return True
    if len(company_core_compact) >= 4 and issuer_compact.startswith(company_core_compact):
        return True

    stop = {
        "SA", "S", "A", "PL", "PLC", "SE", "NV", "INC", "LTD",
        "SPOLKA", "AKCYJNA", "GRUPA", "GROUP", "POLSKA", "POLAND", "HOLDING",
    }
    meaningful = [
        token for token in company_core_words
        if len(token) >= 4 and token not in stop
    ]

    # Alias fallback is allowed only for a genuinely single-word company core.
    # This keeps Tauron -> TAURONPE and Bumech -> BUMECH DEFENSE PARTNERS.
    # A multi-word core such as CI Games or Creotech Instruments must match
    # the complete ordered core above.
    if len(company_core_words) == 1 and len(meaningful) == 1:
        return issuer_compact.startswith(meaningful[0])

    return False


def _company_matches(
    title: str,
    ticker: str,
    company_name: str,
    url: str = "",
) -> bool:
    """Match a GPW report communication to a calendar company."""

    def compact(value: str) -> str:
        return re.sub(r"[^A-Z0-9]+", "", _normalize(value))

    def words(value: str) -> list[str]:
        return re.findall(r"[A-Z0-9]+", _normalize(value))

    ticker_u = str(ticker or "").strip().upper()
    title_words = set(words(title))
    url_words = set(words(url))
    if ticker_u and ticker_u in (title_words | url_words):
        return True

    issuer = str(title or "").split(":", 1)[0]
    issuer_compact = compact(issuer)

    legal_suffixes = {"SA", "S", "A", "PL", "PLC", "SE", "NV", "INC", "LTD"}
    company_core_words = words(company_name)
    while company_core_words and company_core_words[-1] in legal_suffixes:
        company_core_words.pop()
    company_core_compact = "".join(company_core_words)

    # ATG FIX1: exact compact issuer/company match.
    # GPW MATCHER FIX2A: compare the complete ordered company core first.
    if len(company_core_compact) >= 4 and issuer_compact == company_core_compact:
        return True
    if len(company_core_compact) >= 4 and issuer_compact.startswith(company_core_compact):
        return True

    stop = {
        "SA", "S", "A", "PL", "PLC", "SE", "NV", "INC", "LTD",
        "SPOLKA", "AKCYJNA", "GRUPA", "GROUP", "POLSKA", "POLAND", "HOLDING",
    }
    meaningful = [
        token for token in company_core_words
        if len(token) >= 4 and token not in stop
    ]

    # Only a one-word company core may use the Bankier prefix alias fallback.
    if len(company_core_words) == 1 and len(meaningful) == 1:
        return issuer_compact.startswith(meaningful[0])

    return False


def _ensure_table(connection: sqlite3.Connection) -> None:
    connection.execute(
        '''
        CREATE TABLE IF NOT EXISTS report_publications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            company_name TEXT NOT NULL DEFAULT '',
            event_date TEXT NOT NULL,
            published_at TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'BANKIER_ESPI',
            detected_at TEXT NOT NULL,
            UNIQUE(ticker, event_date, source)
        )
        '''
    )
    connection.execute(
        '''
        CREATE INDEX IF NOT EXISTS idx_report_publications_ticker_date
        ON report_publications(ticker, event_date)
        '''
    )


def _default_fetch(url: str) -> str:
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; Inwestor/5.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8", errors="replace")


def _extract_links(html: str) -> list[dict[str, str]]:
    parser = _LinkParser()
    parser.feed(html)
    results = []
    seen = set()
    for text, href in parser.links:
        if not _REPORT_RE.search(text):
            continue
        url = urljoin("https://www.bankier.pl", href)
        key = (text, url)
        if key in seen:
            continue
        seen.add(key)
        results.append({"title": text, "url": url})
    return results



def _extract_strict_half_year_p_links(html: str) -> list[dict[str, str]]:
    """Recover only strict Bankier P /YYYY half-year forms from raw anchors."""
    parser = _LinkParser()
    parser.feed(html)
    strict = re.compile(
        r"\bP\s*/\s*20\d{2}\s*:\s*formularz\s+raportu\s+p[oó]łrocznego\b",
        re.IGNORECASE,
    )
    results = []
    seen = set()
    for title, href in parser.links:
        if not strict.search(title):
            continue
        url = urljoin("https://www.bankier.pl", href)
        key = (title, url)
        if key in seen:
            continue
        seen.add(key)
        results.append({"title": title, "url": url})
    return results

def _extract_text(html: str) -> str:
    class _TextParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts = []
        def handle_data(self, data):
            self.parts.append(data)
    parser = _TextParser()
    parser.feed(html)
    return " ".join(" ".join(parser.parts).split())


def _extract_feed_dates(html: str) -> list[date]:
    text = _extract_text(html)
    values: set[date] = set()

    for match in _DATE_RE.finditer(text):
        try:
            values.add(datetime.strptime(match.group(1), "%d.%m.%Y").date())
        except ValueError:
            pass

    for match in _ISO_DATE_RE.finditer(text):
        try:
            values.add(date.fromisoformat(match.group(1)))
        except ValueError:
            pass

    return sorted(values)


def _extract_published_at(fetch: Callable[[str], str], url: str, event_date: str) -> str:
    try:
        text = _extract_text(fetch(url))
        for match in _DATE_RE.finditer(text):
            parsed_date = datetime.strptime(match.group(1), "%d.%m.%Y").date().isoformat()
            if parsed_date == event_date:
                return f"{parsed_date}T{match.group(2)}:00"
        for match in _ISO_DATE_RE.finditer(text):
            if match.group(1) == event_date:
                return f"{event_date}T{match.group(2)}:00"
    except Exception:
        pass
    return f"{event_date}T00:00:00"


def _extract_recent_published_at(
    fetch: Callable[[str], str],
    url: str,
    start_date: date,
    end_date: date,
) -> str | None:
    """Return the newest publication timestamp inside a bounded recovery window."""
    try:
        text = _extract_text(fetch(url))
    except Exception:
        return None

    values: list[tuple[int, str]] = []
    for match in _DATE_RE.finditer(text):
        try:
            day = datetime.strptime(match.group(1), "%d.%m.%Y").date()
        except ValueError:
            continue
        if start_date <= day <= end_date:
            values.append((match.start(), f"{day.isoformat()}T{match.group(2)}:00"))
    for match in _ISO_DATE_RE.finditer(text):
        try:
            day = date.fromisoformat(match.group(1))
        except ValueError:
            continue
        if start_date <= day <= end_date:
            values.append((match.start(), f"{day.isoformat()}T{match.group(2)}:00"))
    if not values:
        return None
    values.sort(key=lambda item: item[0])
    return values[0][1]


def _watchlist_report_candidates(connection: sqlite3.Connection) -> list[dict[str, str]]:
    """Return enabled GPW watchlist companies without assuming the newest schema."""
    try:
        columns = {
            str(row[1]).strip().lower()
            for row in connection.execute("PRAGMA table_info(watchlist)").fetchall()
        }
    except sqlite3.Error:
        return []
    if not {"ticker", "market"}.issubset(columns):
        return []

    name_expr = "COALESCE(name,'')" if "name" in columns else "''"
    enabled_filter = " AND COALESCE(enabled,1)=1" if "enabled" in columns else ""
    try:
        rows = connection.execute(
            f"SELECT ticker,{name_expr} FROM watchlist "
            "WHERE UPPER(COALESCE(market,''))='GPW' "
            "AND COALESCE(TRIM(ticker),'')<>''"
            + enabled_filter
            + " ORDER BY ticker"
        ).fetchall()
    except sqlite3.Error:
        return []

    return [
        {
            "ticker": str(row[0] or "").strip().upper(),
            "company_name": str(row[1] or "").strip(),
            "event_date": "",
            "candidate_source": "watchlist",
        }
        for row in rows
    ]



def _find_existing_publication_document(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    source: str,
    url: str,
):
    """Return an existing publication for the same source document."""
    normalized_url = str(url or "").strip()
    if not normalized_url:
        return None
    return connection.execute(
        """
        SELECT id,event_date,published_at,title,url,source,detected_at
        FROM report_publications
        WHERE UPPER(ticker)=UPPER(?)
          AND source=?
          AND COALESCE(TRIM(url),'') <> ''
          AND url=?
        ORDER BY id
        LIMIT 1
        """,
        (str(ticker or "").strip(), str(source or "").strip(), normalized_url),
    ).fetchone()


def detect_gpw_report_publications(
    connection: sqlite3.Connection,
    *,
    fetch: Callable[[str], str] | None = None,
    today: date | None = None,
    lookback_days: int = 3,
) -> dict:
    _ensure_table(connection)
    fetch = fetch or _default_fetch
    today = today or date.today()
    start_date = today - timedelta(days=max(0, int(lookback_days)))

    rows = connection.execute(
        '''
        SELECT ticker, COALESCE(company_name,''), event_date
        FROM calendar_events
        WHERE UPPER(COALESCE(event_type,'')) LIKE '%RAPORT%'
          AND COALESCE(TRIM(ticker),'') <> ''
          AND date(event_date) BETWEEN date(?) AND date(?)
        ORDER BY event_date, ticker
        ''',
        (start_date.isoformat(), today.isoformat()),
    ).fetchall()

    candidates = [
        {
            "ticker": str(row[0] or "").strip().upper(),
            "company_name": str(row[1] or "").strip(),
            "event_date": str(row[2] or "").strip(),
            "candidate_source": "calendar",
        }
        for row in rows
    ]

    # VOT FIX1: a past calendar row may disappear as soon as the provider rolls
    # forward to the next scheduled report. Keep active GPW watchlist companies as
    # a bounded recovery universe so a real Bankier/ESPI publication is not lost.
    calendar_tickers = {item["ticker"] for item in candidates}
    for item in _watchlist_report_candidates(connection):
        if item["ticker"] not in calendar_tickers:
            candidates.append(item)

    if not candidates:
        return {
            "status": "skipped",
            "reason": "no_recent_report_events_or_watchlist_companies",
            "candidates": 0,
            "detected": 0,
            "items": [],
        }

    pending = list(candidates)
    detected = []
    detected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    feed_reports = 0
    pages_scanned = 0
    errors = []

    # Bankier archive is paginated. Scan a bounded recovery window.
    for page in range(1, 31):
        if not pending:
            break

        feed_url = (
            BANKIER_COMMUNICATIONS_URL
            if page == 1
            else f"{BANKIER_COMMUNICATIONS_URL}/{page}"
        )

        try:
            feed_html = fetch(feed_url)
        except Exception as exc:
            errors.append(f"page {page}: {exc}")
            continue

        pages_scanned += 1
        links = _extract_links(feed_html)
        # OPM/Bankier recovery: merge strict P /YYYY half-year forms directly
        # from raw anchors. Keep the normal report filter as the primary path.
        strict_p_links = _extract_strict_half_year_p_links(feed_html)
        known_links = {(item["title"], item["url"]) for item in links}
        links.extend(
            item for item in strict_p_links
            if (item["title"], item["url"]) not in known_links
        )
        feed_dates = _extract_feed_dates(feed_html)
        feed_reports += len(links)
        resolved = []

        for candidate in pending:
            for link in links:
                if candidate.get("candidate_source") == "watchlist":
                    company_match = _watchlist_company_matches(link["title"], candidate["ticker"], candidate["company_name"])
                else:
                    company_match = _company_matches(link["title"], candidate["ticker"], candidate["company_name"], link["url"])
                if not company_match:
                    continue

                if candidate.get("candidate_source") == "watchlist":
                    published_at = _extract_recent_published_at(
                        fetch, link["url"], start_date, today
                    )
                    if published_at is None:
                        continue
                    publication_event_date = published_at[:10]
                else:
                    published_at = _extract_published_at(
                        fetch,
                        link["url"],
                        candidate["event_date"],
                    )
                    if not published_at.startswith(candidate["event_date"]):
                        continue
                    publication_event_date = candidate["event_date"]

                # A Bankier/ESPI source URL identifies the publication document.
                # A competing calendar date must not create another publication/event.
                existing_document = _find_existing_publication_document(
                    connection,
                    ticker=candidate["ticker"],
                    source="BANKIER_ESPI",
                    url=link["url"],
                )
                if existing_document is not None:
                    resolved.append(candidate)
                    break

                publication = ReportPublication(
                    ticker=candidate["ticker"],
                    company_name=candidate["company_name"],
                    event_date=publication_event_date,
                    published_at=published_at,
                    title=link["title"],
                    url=link["url"],
                )

                connection.execute(
                    """
                    INSERT INTO report_publications(
                        ticker, company_name, event_date, published_at,
                        title, url, source, detected_at
                    ) VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(ticker,event_date,source) DO UPDATE SET
                        company_name=excluded.company_name,
                        published_at=excluded.published_at,
                        title=excluded.title,
                        url=excluded.url
                    """,
                    (
                        publication.ticker,
                        publication.company_name,
                        publication.event_date,
                        publication.published_at,
                        publication.title,
                        publication.url,
                        publication.source,
                        detected_at,
                    ),
                )
                detected.append(publication.__dict__.copy())
                resolved.append(candidate)
                break

        if resolved:
            resolved_keys = {
                (item["ticker"], item["event_date"], item.get("candidate_source", "calendar"))
                for item in resolved
            }
            pending = [
                item
                for item in pending
                if (item["ticker"], item["event_date"], item.get("candidate_source", "calendar"))
                not in resolved_keys
            ]

        # Bankier archive is newest-first. Stop only when all visible dates
        # on this page are already older than the oldest still-pending event.
        # If no dates are parseable, preserve the previous conservative scan.
        if pending and feed_dates:
            pending_dates = []
            for item in pending:
                try:
                    pending_dates.append(date.fromisoformat(item["event_date"]))
                except (TypeError, ValueError):
                    pass
            # Watchlist fallback candidates have no calendar event_date. For them
            # the bounded lookback start is the oldest date worth recovering.
            if any(not str(item.get("event_date") or "").strip() for item in pending):
                pending_dates.append(start_date)
            if pending_dates and max(feed_dates) < min(pending_dates):
                break

    connection.commit()
    # HA_REPORT_SYNC_FIX1: reconcile recently stored verified publications too.
    # No fresh discovery is required to recover a missing HA event.
    recent = connection.execute(
        "SELECT ticker,event_date,source FROM report_publications "
        "WHERE date(event_date) BETWEEN date(?) AND date(?)",
        ((today - timedelta(days=14)).isoformat(), today.isoformat()),
    ).fetchall()
    notification_update = reconcile_report_notification_events(
        connection,
        publications=[dict(ticker=row[0], event_date=row[1], source=row[2]) for row in recent],
    )
    result = {
        "status": "partial" if errors and pages_scanned == 0 else "success",
        "source": "BANKIER_ESPI",
        "candidates": len(candidates),
        "feed_reports": feed_reports,
        "pages_scanned": pages_scanned,
        "detected": len(detected),
        "unresolved": len(pending),
        "items": detected,
        "notification_events": notification_update,
    }
    if errors:
        result["errors"] = errors
    return result


# HA10a — durable report-publication notification feed for Home Assistant
def reconcile_report_notification_events(connection: sqlite3.Connection, *, publications: list[dict] | None = None) -> dict:
    _ensure_table(connection)
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS report_notification_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_key TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL,
            publication_id INTEGER NOT NULL,
            ticker TEXT NOT NULL,
            company_name TEXT NOT NULL DEFAULT '',
            event_date TEXT NOT NULL,
            published_at TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES auth_users(id) ON DELETE CASCADE,
            FOREIGN KEY(publication_id) REFERENCES report_publications(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_report_notification_events_user_id
        ON report_notification_events(user_id,id);
    """)
    if publications is None:
        return {"observed": 0, "events_created": 0}
    created = observed = 0
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for item in publications:
        ticker = str(item.get("ticker") or "").strip().upper()
        event_date = str(item.get("event_date") or "").strip()
        source = str(item.get("source") or "BANKIER_ESPI").strip()
        if not ticker or not event_date:
            continue
        pub = connection.execute(
            "SELECT id,company_name,published_at,title,url,source FROM report_publications "
            "WHERE UPPER(ticker)=UPPER(?) AND event_date=? AND source=? ORDER BY id DESC LIMIT 1",
            (ticker,event_date,source)).fetchone()
        if pub is None:
            continue
        # Publication dates can differ from the planned calendar date.
        # Only explicitly owned calendar events close to publication qualify.
        owner_ids = set()
        try:
            rows = connection.execute(
                "SELECT DISTINCT o.user_id FROM calendar_events e "
                "JOIN calendar_event_owners o ON o.calendar_event_id=e.id "
                "WHERE UPPER(e.ticker)=UPPER(?) "
                "AND ABS(julianday(e.event_date)-julianday(?))<=3 "
                "AND UPPER(COALESCE(e.event_type,'')) LIKE '%RAPORT%'",
                (ticker,event_date),
            ).fetchall()
            owner_ids.update(int(row[0]) for row in rows)
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower():
                raise

        # Explicit per-user watchlist settings, never global watchlist alone.
        try:
            rows = connection.execute(
                "SELECT DISTINCT s.user_id FROM user_watchlist_settings s "
                "JOIN watchlist w ON w.id=s.watchlist_id "
                "WHERE UPPER(w.ticker)=UPPER(?) AND UPPER(w.market)='GPW' "
                "AND s.enabled=1",
                (ticker,),
            ).fetchall()
            owner_ids.update(int(row[0]) for row in rows)
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower():
                raise

        # Existing trade ownership is an additional explicit user scope.
        try:
            rows = connection.execute(
                "SELECT DISTINCT o.user_id FROM trades t "
                "JOIN trade_owners o ON o.trade_id=t.id "
                "WHERE UPPER(t.ticker)=UPPER(?)",
                (ticker,),
            ).fetchall()
            owner_ids.update(int(row[0]) for row in rows)
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc).lower() and "no such column" not in str(exc).lower():
                raise
        owners = [(uid,) for uid in sorted(owner_ids)]
        for owner in owners:
            uid = int(owner[0]); observed += 1
            event_key = f"{uid}|{int(pub[0])}|{ticker}|{event_date}|{source}"
            cur = connection.execute(
                """INSERT OR IGNORE INTO report_notification_events(
                    event_key,user_id,publication_id,ticker,company_name,event_date,
                    published_at,title,url,source,created_at
                ) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                (event_key,uid,int(pub[0]),ticker,str(pub[1] or item.get("company_name") or ""),
                 event_date,str(pub[2] or item.get("published_at") or ""),
                 str(pub[3] or item.get("title") or ""),str(pub[4] or item.get("url") or ""),
                 str(pub[5] or source),now))
            if int(cur.rowcount or 0) > 0:
                created += 1
    connection.commit()
    return {"observed": observed, "events_created": created}

def list_report_notification_events_after_id(connection: sqlite3.Connection, *, user_id: int, after_id: int = 0, limit: int = 100) -> list[dict]:
    selected_after_id=max(0,int(after_id)); selected_limit=max(1,min(int(limit),500))
    rows=connection.execute(
        """SELECT id,event_key,user_id,publication_id,ticker,company_name,event_date,
                  published_at,title,url,source,created_at
           FROM report_notification_events WHERE user_id=? AND id>? ORDER BY id ASC LIMIT ?""",
        (int(user_id),selected_after_id,selected_limit)).fetchall()
    cols=("id","event_key","user_id","publication_id","ticker","company_name","event_date",
          "published_at","title","url","source","created_at")
    return [dict(zip(cols,row)) for row in rows]


def get_report_publication(
    connection: sqlite3.Connection,
    *,
    ticker: str,
    event_date: str,
) -> dict | None:
    _ensure_table(connection)
    row = connection.execute(
        '''
        SELECT ticker, company_name, event_date, published_at,
               title, url, source, detected_at
        FROM report_publications
        WHERE UPPER(ticker)=UPPER(?) AND event_date=?
        ORDER BY id DESC
        LIMIT 1
        ''',
        (ticker, event_date),
    ).fetchone()
    if row is None:
        return None
    columns = (
        "ticker", "company_name", "event_date", "published_at",
        "title", "url", "source", "detected_at",
    )
    return dict(zip(columns, row))
