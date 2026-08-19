from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.request import Request, urlopen
import re

DEFAULT_GPW_CALENDAR_URL = (
    "https://strefainwestorow.pl/dane/raporty/"
    "lista-publikacji-raportow-okresowych/all"
)
SOURCE = "STREFA_INWESTOROW"


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables = []
        self._table = None
        self._row = None
        self._cell = None
        self._parts = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table":
            if self._table is None:
                self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._table is not None and self._row is not None:
            self._cell = tag
            self._parts = []

    def handle_data(self, data):
        if self._cell is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            value = unescape(" ".join(self._parts))
            value = re.sub(r"\s+", " ", value).strip()
            self._row.append(value)
            self._cell = None
            self._parts = []
        elif tag == "tr" and self._table is not None and self._row is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None


def _normalize_date(raw: str) -> str:
    match = re.fullmatch(r"(\d{2})-(\d{2})-(\d{4})", str(raw or "").strip())
    if not match:
        return ""
    day, month, year = match.groups()
    return f"{year}-{month}-{day}"


def parse_gpw_calendar_html(html_text: str):
    parser = _TableParser()
    parser.feed(str(html_text or ""))
    candidate = None
    for table in parser.tables:
        if not table:
            continue
        header = [str(value).strip() for value in table[0]]
        normalized = {value.lower() for value in header}
        if {"ticker", "data publikacji", "raport"}.issubset(normalized):
            candidate = table
            break
    if candidate is None:
        raise ValueError("Nie znaleziono tabeli kalendarza GPW (Ticker / Data publikacji / Raport).")

    header = [str(value).strip() for value in candidate[0]]
    column_map = {value.lower(): index for index, value in enumerate(header)}
    ticker_idx = column_map["ticker"]
    date_idx = column_map["data publikacji"]
    report_idx = column_map["raport"]
    name_idx = column_map.get("pełna nazwa")

    output = []
    for row in candidate[1:]:
        required = max(ticker_idx, date_idx, report_idx, name_idx if name_idx is not None else 0)
        if len(row) <= required:
            continue
        ticker = str(row[ticker_idx] or "").strip().upper()
        event_date = _normalize_date(row[date_idx])
        report_type = str(row[report_idx] or "").strip()
        company_name = str(row[name_idx] or "").strip() if name_idx is not None else ""
        if not ticker or not event_date or not report_type:
            continue
        output.append({
            "ticker": ticker,
            "company_name": company_name,
            "event_date": event_date,
            "event_type": "RAPORT — WYNIKI",
            "report_type": report_type,
            "source": SOURCE,
        })
    return output


def fetch_gpw_financial_calendar(*, url: str = DEFAULT_GPW_CALENDAR_URL, timeout: int = 30, opener: Any | None = None):
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/117 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.5",
    })
    open_fn = opener or urlopen
    with open_fn(request, timeout=timeout) as response:
        raw = response.read()
    return parse_gpw_calendar_html(raw.decode("utf-8", errors="replace"))
