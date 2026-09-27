from __future__ import annotations

from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import unquote
from urllib.request import Request, urlopen
import re

DEFAULT_GPW_DIVIDEND_URL = "https://www.bankier.pl/gielda/dywidendy"
SOURCE = "BANKIER"

# Bankier uses company/profile slugs in links, which are not always the
# canonical GPW ticker used by Inwestor/XTB. Keep explicit aliases for
# confirmed mismatches so provider rows join correctly with portfolio data.
BANKIER_TICKER_ALIASES = {
    "ESOTIQ": "EAH",
    "VOTUM": "VOT",
}

def _canonical_ticker(value: str) -> str:
    ticker = str(value or "").strip().upper()
    return BANKIER_TICKER_ALIASES.get(ticker, ticker)


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[dict[str, Any]]]] = []
        self._table = None
        self._row = None
        self._cell = None
        self._parts: list[str] = []
        self._hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "table" and self._table is None:
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in {"td", "th"} and self._table is not None and self._row is not None:
            self._cell = tag
            self._parts = []
            self._hrefs = []
        elif tag == "a" and self._cell is not None:
            href = dict(attrs).get("href")
            if href:
                self._hrefs.append(str(href))

    def handle_data(self, data):
        if self._cell is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self._cell is not None and self._row is not None:
            value = unescape(" ".join(self._parts))
            value = re.sub(r"\s+", " ", value).strip()
            self._row.append({"text": value, "hrefs": list(self._hrefs)})
            self._cell = None
            self._parts = []
            self._hrefs = []
        elif tag == "tr" and self._table is not None and self._row is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            if self._table:
                self.tables.append(self._table)
            self._table = None


def _text(cell: Any) -> str:
    if isinstance(cell, dict):
        return str(cell.get("text") or "")
    return str(cell or "")


def _norm_header(value: Any) -> str:
    value = _text(value).strip().lower().replace("\xa0", " ")
    value = re.sub(r"[\n\r]+", " ", value)
    return re.sub(r"\s+", " ", value).strip(" :")


def _find_column(headers: list[str], aliases: tuple[str, ...]) -> int | None:
    normalized_aliases = tuple(_norm_header(alias) for alias in aliases)
    for index, header in enumerate(headers):
        if header in normalized_aliases:
            return index
    for index, header in enumerate(headers):
        if any(alias in header for alias in normalized_aliases):
            return index
    return None


def _date(value: Any) -> str:
    text = _text(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = re.search(r"(\d{2})[.\-/](\d{2})[.\-/](\d{4})", text)
    if match:
        day, month, year = match.groups()
        return f"{year}-{month}-{day}"
    return ""


def _amount(value: Any) -> float | None:
    text = _text(value).replace("\xa0", " ").lower().replace("pln", "").replace("zł", "").strip()
    text = re.sub(r"\s+", "", text).replace(",", ".")
    match = re.search(r"-?\d+(?:\.\d+)?", text)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def _ticker_from_href(href: str) -> str:
    href = unquote(str(href or ""))
    patterns = (
        r"/gielda/notowania/akcje/([^/?#]+)",
        r"/inwestowanie/profile/quote\.html\?symbol=([^&#]+)",
    )
    for pattern in patterns:
        match = re.search(pattern, href, re.IGNORECASE)
        if match:
            ticker = match.group(1).strip().upper()
            if re.fullmatch(r"[A-Z0-9._-]{2,20}", ticker):
                return ticker
    return ""


def _ticker_and_name(cell: Any) -> tuple[str, str]:
    text = re.sub(r"\s+", " ", _text(cell)).strip()
    hrefs = cell.get("hrefs", []) if isinstance(cell, dict) else []
    for href in hrefs:
        ticker = _ticker_from_href(href)
        if ticker:
            return ticker, text or ticker
    if not text:
        return "", ""
    tokens = re.findall(r"[A-Z0-9._-]{2,20}", text.upper())
    if tokens:
        return tokens[0], text
    return "", text


def parse_gpw_dividend_html(html_text: str) -> list[dict[str, Any]]:
    """Parse the current Bankier GPW/NewConnect dividend calendar.

    Bankier's live table uses shorter labels such as ``Dywidenda`` rather than
    the older/test label ``Kwota dywidendy``.  Column aliases are intentional:
    the provider remains strict about meaning but is tolerant of presentation
    wording.  ``Dzień dywidendy`` is preserved as the explicit last day with
    dividend rights.  No ex-date is inferred by calendar arithmetic.
    """
    parser = _TableParser()
    parser.feed(str(html_text or ""))

    candidate = None
    columns: dict[str, int] = {}
    for table in parser.tables:
        if not table:
            continue
        # Bankier may render a caption/group row before the real header, so
        # inspect the first few rows instead of assuming table[0].
        for header_row_index, header_row in enumerate(table[:5]):
            headers = [_norm_header(v) for v in header_row]
            cmap = {
                "company": _find_column(headers, ("spółka", "spolka", "emitent")),
                "last_buy": _find_column(headers, ("dzień dywidendy", "dzien dywidendy")),
                "amount": _find_column(headers, ("dywidenda", "dywidenda na akcję", "dywidenda na akcje", "kwota dywidendy")),
                "status": _find_column(headers, ("status",)),
                "payment": _find_column(headers, ("dzień wypłaty", "dzien wyplaty", "data wypłaty", "data wyplaty", "wypłata", "wyplata")),
            }
            if all(cmap[key] is not None for key in ("company", "last_buy", "amount")):
                candidate = table[header_row_index + 1 :]
                columns = {key: int(value) for key, value in cmap.items() if value is not None}
                break
        if candidate is not None:
            break

    if candidate is None:
        raise ValueError("Nie znaleziono tabeli dywidend GPW (Spółka / Dzień dywidendy / Dywidenda).")

    output: list[dict[str, Any]] = []
    for row in candidate:
        required = max(columns[key] for key in ("company", "last_buy", "amount"))
        if len(row) <= required:
            continue
        ticker, company_name = _ticker_and_name(row[columns["company"]])
        ticker = _canonical_ticker(ticker)
        last_buy = _date(row[columns["last_buy"]])
        amount = _amount(row[columns["amount"]])
        payment = _date(row[columns["payment"]]) if "payment" in columns and len(row) > columns["payment"] else ""
        status = _text(row[columns["status"]]).strip().upper() if "status" in columns and len(row) > columns["status"] else ""
        if not ticker or not last_buy or amount is None:
            continue
        output.append({
            "ticker": ticker,
            "company_name": company_name,
            "last_buy_with_right": last_buy,
            "payment_date": payment,
            "amount_per_share": amount,
            "currency": "PLN",
            "status": status,
            "source": SOURCE,
        })
    return output


def fetch_gpw_dividend_calendar(*, url: str = DEFAULT_GPW_DIVIDEND_URL, timeout: int = 30, opener: Any | None = None):
    request = Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/117 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.5",
    })
    open_fn = opener or urlopen
    with open_fn(request, timeout=timeout) as response:
        raw = response.read()
    return parse_gpw_dividend_html(raw.decode("utf-8", errors="replace"))
