from __future__ import annotations

import asyncio
import logging
import time
from datetime import timedelta
from typing import Any
from urllib.parse import quote

import aiohttp

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_API_TOKEN,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ENTITY_ENDPOINT,
    BUY_SIGNALS_ENDPOINT,
    BUY_SIGNAL_EVENTS_ENDPOINT,
    REPORT_EVENTS_ENDPOINT,
    REPORT_NOTIFICATIONS_ENDPOINT,
    RECENT_REPORTS_ENDPOINT,
    UPCOMING_REPORTS_ENDPOINT,
    DIVIDEND_CALENDAR_ENDPOINT,
    DIVIDEND_EVENTS_ENDPOINT,
    SYSTEM_ALERTS_ENDPOINT,
    HISTORY_ENDPOINT,
    HISTORY_PERIOD,
    HISTORY_REFRESH_SECONDS,
)

_LOGGER = logging.getLogger(__name__)


def _normalize_base_url(value: str) -> str:
    return str(value or "").strip().rstrip("/")


def _entity_map(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = payload.get("entities")
    if not isinstance(rows, list):
        raise ValueError("Brak poprawnej listy entities.")
    result: dict[str, dict[str, Any]] = {}
    for item in rows:
        if not isinstance(item, dict):
            continue
        key = str(item.get("entity_key") or "").strip()
        if not key:
            continue
        result[key] = dict(item)
    return result


def _buy_signal_entity(payload: dict[str, Any]) -> dict[str, Any]:
    """Build one safe HA entity for the HA9c Buy Signals card.

    Inwestor remains the only decision engine.  The Home Assistant integration
    merely republishes the already-computed HA9a KUP 1 / KUP 2 / KUP 3 rows.
    Private purchase levels and notes are intentionally not accepted here.
    """
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("Endpoint /buy-signals nie zwrócił status=ok.")

    groups: dict[str, list[dict[str, Any]]] = {
        "kup1": [],
        "kup2": [],
        "kup3": [],
    }
    expected = (("kup1", "KUP 1"), ("kup2", "KUP 2"), ("kup3", "KUP 3"))

    for field, signal in expected:
        rows = payload.get(field)
        if rows is None:
            rows = []
        if not isinstance(rows, list):
            raise ValueError(f"Niepoprawna grupa {field} w /buy-signals.")
        for raw in rows:
            if not isinstance(raw, dict):
                continue
            if str(raw.get("signal") or "").strip().upper() != signal:
                continue
            ticker = str(raw.get("ticker") or "").strip()
            market = str(raw.get("market") or "").strip()
            if not ticker or not market:
                continue
            try:
                current_price = float(raw.get("current_price") or 0.0)
            except (TypeError, ValueError):
                current_price = 0.0
            groups[field].append({
                "ticker": ticker,
                "name": str(raw.get("name") or ticker),
                "market": market,
                "currency": str(raw.get("currency") or ""),
                "current_price": current_price,
                "quote_time": str(raw.get("quote_time") or ""),
                "signal": signal,
            })

    for rows in groups.values():
        rows.sort(key=lambda item: (str(item["market"]).upper(), str(item["ticker"]).upper()))

    counts = {
        "KUP 1": len(groups["kup1"]),
        "KUP 2": len(groups["kup2"]),
        "KUP 3": len(groups["kup3"]),
    }
    total = sum(counts.values())
    return {
        "entity_key": "inwestor_buy_signals",
        "name": "Inwestor — sygnały kupna",
        "state": total,
        "unit": "count",
        "attributes": {
            "scope": "buy_signals",
            "entity_role": "buy_signals",
            "metric": "active_buy_signals",
            "foundation": "HA9c",
            "source_foundation": str(payload.get("foundation") or "HA9a"),
            "total": total,
            "counts": counts,
            "kup1": groups["kup1"],
            "kup2": groups["kup2"],
            "kup3": groups["kup3"],
        },
    }



def _report_notifications_entity(payload: dict[str, Any]) -> dict[str, Any]:
    """HA10b: safe presentation projection; Inwestor remains source of truth."""
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("Endpoint /report-notifications nie zwrócił status=ok.")
    rows = payload.get("items") or []
    if not isinstance(rows, list):
        raise ValueError("Niepoprawna lista items w /report-notifications.")
    upcoming, results = [], []
    for raw in rows:
        if not isinstance(raw, dict): continue
        kind=str(raw.get("kind") or "").strip().upper()
        if kind not in {"UPCOMING_REPORT","RESULTS_AVAILABLE"}: continue
        ticker=str(raw.get("ticker") or "").strip()
        event_date=str(raw.get("event_date") or "")[:10]
        if not ticker or not event_date: continue
        try: days=int(raw.get("days"))
        except (TypeError,ValueError): continue
        item={"kind":kind,"ticker":ticker,"company_name":str(raw.get("company_name") or ticker).strip() or ticker,
              "event_date":event_date,"days":days,"period_end":str(raw.get("period_end") or "")[:10],
              "message":str(raw.get("message") or "").strip()}
        (upcoming if kind=="UPCOMING_REPORT" else results).append(item)
    upcoming.sort(key=lambda x:(int(x["days"]),str(x["ticker"]).upper()))
    results.sort(key=lambda x:(abs(int(x["days"])),str(x["ticker"]).upper()))
    items=upcoming+results
    return {"entity_key":"inwestor_report_notifications","name":"Inwestor — raporty","state":len(items),"unit":"count",
            "attributes":{"scope":"report_notifications","entity_role":"report_notifications","metric":"report_notifications",
            "foundation":"HA10b","source_foundation":str(payload.get("foundation") or ""),"total":len(items),
            "upcoming_count":len(upcoming),"results_count":len(results),"upcoming":upcoming,"results":results,"items":items}}



def _upcoming_reports_entity(payload):
    payload = payload if isinstance(payload, dict) else {}
    safe_items = []
    for raw in payload.get("items") or []:
        if not isinstance(raw, dict):
            continue
        safe_items.append({
            "ticker": str(raw.get("ticker") or ""),
            "company_name": str(raw.get("company_name") or ""),
            "event_date": str(raw.get("event_date") or ""),
            "days_until": raw.get("days_until"),
            "status": str(raw.get("status") or ""),
            "source": str(raw.get("source") or ""),
            "in_portfolio": bool(raw.get("in_portfolio")),
            "in_watchlist": bool(raw.get("in_watchlist")),
            "mine": bool(raw.get("mine")),
        })
    return {
        "entity_key": "inwestor_upcoming_reports",
        "name": "Inwestor — nadchodzące raporty",
        "state": len(safe_items),
        "attributes": {
            "foundation": "HA11b",
            "horizon_days": payload.get("horizon_days", 7),
            "total": len(safe_items),
            "items": safe_items,
        },
    }


def _recent_reports_entity(payload: dict[str, Any]) -> dict[str, Any]:
    """HA11a: safe projection of recent reports evaluated by Inwestor."""
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("Endpoint /recent-reports nie zwrócił status=ok.")
    rows = payload.get("items") or []
    if not isinstance(rows, list):
        raise ValueError("Niepoprawna lista items w /recent-reports.")
    items: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        ticker = str(raw.get("ticker") or "").strip()
        if not ticker:
            continue
        try:
            stars = max(0, min(5, int(raw.get("stars") or 0)))
        except (TypeError, ValueError):
            stars = 0
        try:
            score = None if raw.get("score") is None else round(float(raw.get("score")), 1)
        except (TypeError, ValueError):
            score = None
        def pct(name: str):
            try:
                return None if raw.get(name) is None else round(float(raw.get(name)), 1)
            except (TypeError, ValueError):
                return None
        items.append({
            "id": raw.get("id"),
            "ticker": ticker,
            "company_name": str(raw.get("company_name") or ticker).strip() or ticker,
            "event_date": str(raw.get("event_date") or "")[:10],
            "published_at": str(raw.get("published_at") or ""),
            "title": str(raw.get("title") or "").strip(),
            "url": str(raw.get("url") or "").strip(),
            "source": str(raw.get("source") or "").strip(),
            "score": score,
            "max_score": pct("max_score"),
            "rating": str(raw.get("rating") or "BRAK DANYCH").strip().upper() or "BRAK DANYCH",
            "stars": stars,
            "stars_text": str(raw.get("stars_text") or ("★" * stars + "☆" * (5 - stars))),
            "assessment": str(raw.get("assessment") or "Brak oceny raportu").strip(),
            "coverage_pct": pct("coverage_pct"),
            "strengths": [str(x) for x in (raw.get("strengths") or []) if str(x).strip()],
            "weaknesses": [str(x) for x in (raw.get("weaknesses") or []) if str(x).strip()],
            "method": str(raw.get("method") or "").strip(),
        })
    return {
        "entity_key": "inwestor_recent_reports",
        "name": "Inwestor — nowe raporty",
        "state": len(items),
        "unit": "count",
        "attributes": {
            "scope": "recent_reports",
            "entity_role": "recent_reports",
            "metric": "recent_reports",
            "foundation": "HA11a",
            "source_foundation": str(payload.get("foundation") or ""),
            "total": len(items),
            "items": items,
        },
    }



def _dividend_calendar_entity(payload: dict[str, Any]) -> dict[str, Any]:
    """HA12b.2: safe Home Assistant projection of Inwestor dividend calendar."""
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("Endpoint /dividend-calendar nie zwrócił status=ok.")
    rows = payload.get("items") or []
    if not isinstance(rows, list):
        raise ValueError("Niepoprawna lista items w /dividend-calendar.")
    items: list[dict[str, Any]] = []
    for raw in rows:
        if not isinstance(raw, dict):
            continue
        ticker = str(raw.get("ticker") or "").strip()
        event_date = str(raw.get("event_date") or "")[:10]
        if not ticker or not event_date:
            continue
        def number(name: str):
            value = raw.get(name)
            if value is None:
                return None
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
        try:
            days_until = int(raw.get("days_until"))
        except (TypeError, ValueError):
            days_until = None
        items.append({
            "ticker": ticker,
            "company_name": str(raw.get("company_name") or ticker).strip() or ticker,
            "event_date": event_date,
            "payment_date": str(raw.get("payment_date") or "")[:10],
            "days_until": days_until,
            "amount_per_share": number("amount_per_share"),
            "dividend_yield": number("dividend_yield"),
            "currency": str(raw.get("currency") or "").strip().upper(),
            "owned": bool(raw.get("owned")),
            "shares": number("shares"),
            "expected_gross": number("expected_gross"),
            "account_type": str(raw.get("account_type") or "").strip(),
            "status": str(raw.get("status") or "").strip(),
        })
    items.sort(key=lambda item: (item["event_date"], str(item["ticker"]).upper(), str(item["account_type"]).upper()))
    owned_count = sum(1 for item in items if item["owned"])
    return {
        "entity_key": "inwestor_dividend_calendar",
        "name": "Inwestor — dywidendy",
        "state": len(items),
        "unit": "count",
        "attributes": {
            "scope": "dividend_calendar",
            "entity_role": "dividend_calendar",
            "metric": "upcoming_dividends",
            "foundation": "HA12b.2",
            "source_foundation": str(payload.get("foundation") or ""),
            "horizon_days": payload.get("horizon_days", 60),
            "total": len(items),
            "owned_count": owned_count,
            "items": items,
        },
    }


def _event_title_and_message(event: dict[str, Any]) -> tuple[str, str]:
    signal = str(event.get("to_signal") or "").strip().upper()
    emoji = {"KUP 1": "🟢", "KUP 2": "🟠", "KUP 3": "🔴"}.get(signal, "ℹ️")
    ticker = str(event.get("ticker") or "").strip()
    name = str(event.get("name") or ticker).strip()
    market = str(event.get("market") or "").strip()
    currency = str(event.get("currency") or "").strip()
    before = str(event.get("from_signal") or "").strip()
    after = str(event.get("to_signal") or "").strip()
    try:
        price = float(event.get("current_price"))
        price_text = f"{price:.2f}".replace(".", ",")
    except (TypeError, ValueError):
        price_text = "?"
    title = f"{emoji} Inwestor 5.0 — {after or 'zmiana sygnału'}"
    message = f"{ticker} — {name}\nZmiana: {before or '?'} → {after or '?'}\nKurs: {price_text} {currency}".strip()
    if market:
        message += f"\nRynek: {market}"
    return title, message


def _is_history_entity(item: dict[str, Any]) -> bool:
    attrs = item.get("attributes")
    if not isinstance(attrs, dict):
        return False
    return (
        str(attrs.get("metric") or "") == "price"
        and str(attrs.get("entity_role") or "") in {"portfolio", "watchlist"}
        and bool(str(attrs.get("ticker") or "").strip())
        and bool(str(attrs.get("market") or "").strip())
    )




def _system_dashboard_entity(payload: dict[str, Any]) -> dict[str, Any]:
    """HA13a: safe projection of backend/system freshness for the System dashboard."""
    if str(payload.get("status") or "").lower() != "ok":
        raise ValueError("Endpoint /system-alerts nie zwrócił status=ok.")
    health = dict(payload.get("health") or {})
    freshness = dict(payload.get("freshness") or {})
    alerts = payload.get("alerts") or []
    if not isinstance(alerts, list):
        alerts = []
    safe_alerts = []
    for raw in alerts:
        if not isinstance(raw, dict):
            continue
        safe_alerts.append({
            "code": str(raw.get("code") or ""),
            "severity": str(raw.get("severity") or ""),
            "scope": str(raw.get("scope") or ""),
            "message": str(raw.get("message") or ""),
        })
    def source(name: str) -> dict[str, Any]:
        raw = dict(freshness.get(name) or {})
        failed_items = raw.get("failed_items") or []
        if not isinstance(failed_items, list):
            failed_items = []
        return {
            "status": str(raw.get("status") or "UNKNOWN"),
            "finished_at": str(raw.get("finished_at") or ""),
            "scope": str(raw.get("scope") or ""),
            "updated": int(raw.get("updated") or 0),
            "targets": int(raw.get("targets") or 0),
            "failed": int(raw.get("failed") or 0),
            "failed_items": [str(value) for value in failed_items],
        }
    overall = str(payload.get("overall") or "UNKNOWN").upper()
    return {
        "entity_key": "inwestor_system_status",
        "name": "Inwestor — stan systemu",
        "state": overall,
        "attributes": {
            "scope": "system_status",
            "entity_role": "system_status",
            "metric": "system_health",
            "overall": overall,
            "alert_count": int(payload.get("alert_count") or len(safe_alerts)),
            "alerts": safe_alerts,
            "backend": str(health.get("backend") or "unknown"),
            "database": str(health.get("database") or "UNKNOWN"),
            "schema_version": int(health.get("schema_version") or 0),
            "full_update": source("full_update"),
            "gpw": source("gpw"),
            "usa": source("usa"),
            "foundation": "HA13a",
        },
    }

class InwestorCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        self.base_url = _normalize_base_url(entry.data[CONF_BASE_URL])
        self.api_token = str(entry.data[CONF_API_TOKEN])
        interval = int(entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ))
        self._history_cache: dict[tuple[str, str], dict[str, Any]] = {}
        self._history_last_refresh = 0.0
        self._buy_signal_event_cursor = 0
        self._buy_signal_event_initialized = False
        self._buy_signal_event_store = None
        self._buy_signal_event_store_data: dict[str, Any] = {}
        self._report_event_cursor = 0
        self._report_event_initialized = False
        self._report_event_store = None
        self._report_event_store_data: dict[str, Any] = {}
        self._dividend_event_cursor = 0
        self._dividend_event_initialized = False
        self._dividend_event_store = None
        self._dividend_event_store_data: dict[str, Any] = {}
        super().__init__(
            hass,
            logger=_LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=max(15, interval)),
        )

    @property
    def endpoint(self) -> str:
        return f"{self.base_url}{ENTITY_ENDPOINT}"


    @property
    def buy_signals_endpoint(self) -> str:
        return f"{self.base_url}{BUY_SIGNALS_ENDPOINT}"

    @property
    def buy_signal_events_endpoint(self) -> str:
        return f"{self.base_url}{BUY_SIGNAL_EVENTS_ENDPOINT}"

    @property
    def report_events_endpoint(self) -> str:
        return f"{self.base_url}{REPORT_EVENTS_ENDPOINT}"

    @property
    def report_notifications_endpoint(self) -> str:
        return f"{self.base_url}{REPORT_NOTIFICATIONS_ENDPOINT}"

    @property
    def upcoming_reports_endpoint(self) -> str:
        return f"{self.base_url}{UPCOMING_REPORTS_ENDPOINT}"

    @property
    def recent_reports_endpoint(self) -> str:
        return f"{self.base_url}{RECENT_REPORTS_ENDPOINT}"

    @property
    def system_alerts_endpoint(self) -> str:
        return f"{self.base_url}{SYSTEM_ALERTS_ENDPOINT}"

    @property
    def dividend_calendar_endpoint(self) -> str:
        return f"{self.base_url}{DIVIDEND_CALENDAR_ENDPOINT}"

    @property
    def dividend_events_endpoint(self) -> str:
        return f"{self.base_url}{DIVIDEND_EVENTS_ENDPOINT}"

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_token}",
            "Accept": "application/json",
        }

    async def _read_json(self, url: str) -> dict[str, Any]:
        session = async_get_clientsession(self.hass)
        async with session.get(
            url,
            headers=self._headers,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as response:
            if response.status in {401, 403}:
                raise UpdateFailed("Inwestor odrzucił token lub grant Home Assistant.")
            if response.status != 200:
                raise UpdateFailed(f"Inwestor zwrócił HTTP {response.status}.")
            payload = await response.json()
        if not isinstance(payload, dict):
            raise UpdateFailed("Niepoprawna odpowiedź JSON z Inwestora.")
        return payload

    def _history_url(self, *, ticker: str, market: str) -> str:
        path = HISTORY_ENDPOINT.format(ticker=quote(str(ticker), safe=""))
        return (
            f"{self.base_url}{path}"
            f"?market={quote(str(market), safe='')}&period={quote(HISTORY_PERIOD, safe='')}"
        )


    async def _persist_report_event_cursor(self) -> None:
        store = self._report_event_store
        if store is None:
            _LOGGER.warning("HA10c report cursor Store unavailable")
            return
        payload = dict(self._report_event_store_data or {})
        entries = dict(payload.get("entries") or {})
        entries[str(self.entry.entry_id)] = {"cursor": max(0, int(self._report_event_cursor or 0)), "initialized": bool(self._report_event_initialized)}
        payload["entries"] = entries
        try:
            await store.async_save(payload)
        except Exception as exc:
            _LOGGER.error("HA10c failed to persist report cursor: %s", exc)
            return
        self._report_event_store_data = payload

    async def _process_report_events(self) -> None:
        limit = 100
        if not self._report_event_initialized:
            cursor = max(0, int(self._report_event_cursor))
            while True:
                payload = await self._read_json(f"{self.report_events_endpoint}?after_id={cursor}&limit={limit}")
                events = payload.get("events") or []
                if not isinstance(events, list): events = []
                latest = cursor
                try: latest = max(latest, int(payload.get("latest_event_id") or cursor))
                except (TypeError, ValueError): pass
                for event in events:
                    if isinstance(event, dict):
                        try: latest = max(latest, int(event.get("id") or 0))
                        except (TypeError, ValueError): pass
                if latest <= cursor: break
                cursor = latest
                if len(events) < limit: break
            self._report_event_cursor = cursor
            self._report_event_initialized = True
            await self._persist_report_event_cursor()
            return
        payload = await self._read_json(f"{self.report_events_endpoint}?after_id={self._report_event_cursor}&limit={limit}")
        events = payload.get("events") or []
        if not isinstance(events, list): events = []
        for event in events:
            if not isinstance(event, dict): continue
            try: event_id = int(event.get("id") or 0)
            except (TypeError, ValueError): continue
            if event_id <= self._report_event_cursor: continue
            ticker = str(event.get("ticker") or "GPW").strip() or "GPW"
            company = str(event.get("company_name") or ticker).strip() or ticker
            title = f"📊 Inwestor 5.0 — nowy raport {ticker}"
            message = f"{company} opublikował raport finansowy."
            try:
                await self.hass.services.async_call("notify", "mobile_app_23078pnd5g", {"title": title, "message": message}, blocking=True)
            except Exception:
                _LOGGER.exception("Inwestor HA10c: failed to send report event id=%s", event_id)
                return
            self._report_event_cursor = event_id
            await self._persist_report_event_cursor()

    async def _persist_dividend_event_cursor(self) -> None:
        store = self._dividend_event_store
        if store is None:
            _LOGGER.warning("HA12c.2 dividend cursor Store unavailable")
            return
        payload = dict(self._dividend_event_store_data or {})
        entries = dict(payload.get("entries") or {})
        entries[str(self.entry.entry_id)] = {
            "cursor": max(0, int(self._dividend_event_cursor or 0)),
            "initialized": bool(self._dividend_event_initialized),
        }
        payload["entries"] = entries
        try:
            await store.async_save(payload)
        except Exception as exc:
            _LOGGER.error("HA12c.2 failed to persist dividend cursor: %s", exc)
            return
        self._dividend_event_store_data = payload

    async def _process_dividend_events(self) -> None:
        page_limit = 100
        if not self._dividend_event_initialized:
            baseline_cursor = max(0, int(self._dividend_event_cursor))
            while True:
                payload = await self._read_json(
                    f"{self.dividend_events_endpoint}?after_id={baseline_cursor}&limit={page_limit}&notice_days=7"
                )
                raw_events = payload.get("events") or []
                events = raw_events if isinstance(raw_events, list) else []
                page_latest = baseline_cursor
                try:
                    page_latest = max(page_latest, int(payload.get("latest_event_id") or baseline_cursor))
                except (TypeError, ValueError):
                    pass
                for event in events:
                    if isinstance(event, dict):
                        try:
                            page_latest = max(page_latest, int(event.get("id") or 0))
                        except (TypeError, ValueError):
                            pass
                if page_latest <= baseline_cursor:
                    break
                baseline_cursor = page_latest
                if len(events) < page_limit:
                    break
            self._dividend_event_cursor = baseline_cursor
            self._dividend_event_initialized = True
            await self._persist_dividend_event_cursor()
            return

        payload = await self._read_json(
            f"{self.dividend_events_endpoint}?after_id={max(0, int(self._dividend_event_cursor))}&limit={page_limit}&notice_days=7"
        )
        raw_events = payload.get("events") or []
        events = raw_events if isinstance(raw_events, list) else []
        for event in events:
            if not isinstance(event, dict):
                continue
            try:
                event_id = int(event.get("id") or 0)
            except (TypeError, ValueError):
                continue
            if event_id <= int(self._dividend_event_cursor):
                continue
            ticker = str(event.get("ticker") or "GPW").strip().upper() or "GPW"
            company = str(event.get("company_name") or ticker).strip() or ticker
            event_date = str(event.get("event_date") or "").strip()
            account_type = str(event.get("account_type") or "").strip()
            currency = str(event.get("currency") or "PLN").strip() or "PLN"
            days_until = int(event.get("days_until") or 0)
            amount = event.get("amount_per_share")
            shares = event.get("shares")
            expected = event.get("expected_gross")
            title = f"💰 Inwestor 5.0 — dywidenda {ticker}"
            parts = [f"{company}: prawo do dywidendy {event_date}"]
            if days_until == 0: parts.append("ostatni dzień z prawem: dziś")
            elif days_until == 1: parts.append("za 1 dzień")
            elif days_until > 1: parts.append(f"za {days_until} dni")
            if amount is not None: parts.append(f"{amount} {currency}/akcję")
            if shares is not None: parts.append(f"{shares} akcji")
            if expected is not None: parts.append(f"oczekiwane brutto {expected} {currency}")
            if account_type: parts.append(account_type)
            message = " • ".join(parts)
            try:
                await self.hass.services.async_call(
                    "notify", "mobile_app_23078pnd5g",
                    {"title": title, "message": message}, blocking=True,
                )
            except Exception:
                _LOGGER.exception("Inwestor HA12c.2: failed to send dividend event id=%s", event_id)
                return
            self._dividend_event_cursor = event_id
            await self._persist_dividend_event_cursor()

    async def _persist_buy_signal_event_cursor(self) -> None:
        """Persist the delivered-event cursor across full Home Assistant restarts."""
        store = self._buy_signal_event_store
        if store is None:
            _LOGGER.warning("HA9d.2 cursor Store is unavailable; cursor is runtime-only")
            return
        payload = dict(self._buy_signal_event_store_data or {})
        entries = dict(payload.get("entries") or {})
        entries[str(self.entry.entry_id)] = {
            "cursor": max(0, int(self._buy_signal_event_cursor or 0)),
            "initialized": bool(self._buy_signal_event_initialized),
        }
        payload["entries"] = entries
        try:
            await store.async_save(payload)
        except Exception as exc:
            _LOGGER.error("HA9d.2 failed to persist buy-signal event cursor: %s", exc)
            return
        self._buy_signal_event_store_data = payload

    async def _process_buy_signal_events(self) -> None:
        # First contact: drain the complete historical backlog page by page
        # without notifications, then persist the final durable cursor.
        page_limit = 100

        if not self._buy_signal_event_initialized:
            baseline_cursor = max(0, int(self._buy_signal_event_cursor))

            while True:
                url = (
                    f"{self.buy_signal_events_endpoint}"
                    f"?after_id={baseline_cursor}&limit={page_limit}"
                )
                payload = await self._read_json(url)

                raw_events = payload.get("events") or []
                events = raw_events if isinstance(raw_events, list) else []

                page_latest = baseline_cursor
                try:
                    page_latest = max(
                        page_latest,
                        int(payload.get("latest_event_id") or baseline_cursor),
                    )
                except (TypeError, ValueError):
                    pass

                for event in events:
                    if not isinstance(event, dict):
                        continue
                    try:
                        page_latest = max(page_latest, int(event.get("id") or 0))
                    except (TypeError, ValueError):
                        continue

                if page_latest <= baseline_cursor:
                    break

                baseline_cursor = page_latest

                if len(events) < page_limit:
                    break

            self._buy_signal_event_cursor = baseline_cursor
            self._buy_signal_event_initialized = True
            await self._persist_buy_signal_event_cursor()
            return

        url = (
            f"{self.buy_signal_events_endpoint}"
            f"?after_id={max(0, int(self._buy_signal_event_cursor))}&limit={page_limit}"
        )
        payload = await self._read_json(url)

        raw_events = payload.get("events") or []
        events = raw_events if isinstance(raw_events, list) else []

        for event in events:
            if not isinstance(event, dict):
                continue

            try:
                event_id = int(event.get("id") or 0)
            except (TypeError, ValueError):
                continue

            if event_id <= int(self._buy_signal_event_cursor):
                continue

            title, message = _event_title_and_message(event)

            try:
                await self.hass.services.async_call(
                    "notify",
                    "mobile_app_23078pnd5g",
                    {"title": title, "message": message},
                    blocking=True,
                )
            except Exception:
                _LOGGER.exception(
                    "Inwestor HA9d.2: failed to send buy-signal event id=%s",
                    event_id,
                )
                return

            self._buy_signal_event_cursor = event_id
            await self._persist_buy_signal_event_cursor()

    async def _fetch_history(
        self,
        semaphore: asyncio.Semaphore,
        instrument_key: tuple[str, str],
        item: dict[str, Any],
    ):
        attrs = item.get("attributes")
        if not isinstance(attrs, dict):
            return instrument_key, None
        ticker = str(attrs.get("ticker") or "").strip()
        market = str(attrs.get("market") or "").strip()
        if not ticker or not market:
            return instrument_key, None
        try:
            async with semaphore:
                payload = await self._read_json(self._history_url(ticker=ticker, market=market))
        except Exception as exc:
            _LOGGER.warning(
                "HA8e history refresh failed for %s/%s: %s",
                instrument_key[0],
                instrument_key[1],
                exc,
            )
            return instrument_key, None
        rows = payload.get("items")
        if not isinstance(rows, list):
            rows = []
        safe_rows = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            date = str(row.get("date") or "").strip()
            try:
                close = float(row.get("close"))
            except (TypeError, ValueError):
                continue
            if date and close > 0:
                safe_rows.append({"date": date, "close": close})
        return instrument_key, {
            "items": safe_rows,
            "count": len(safe_rows),
            "count_total": int(payload.get("count_total") or len(safe_rows)),
            "source": str(payload.get("source") or ""),
            "period": str(payload.get("period") or HISTORY_PERIOD),
        }

    async def _enrich_history(self, entities: dict[str, dict[str, Any]]) -> None:
        wanted = {
            key: item for key, item in entities.items()
            if isinstance(item, dict) and _is_history_entity(item)
        }

        # HA8e: one history request/cache entry per unique market+ticker.
        # The same instrument may occur on multiple accounts/entities.
        instruments: dict[tuple[str, str], dict[str, Any]] = {}
        entity_instrument_keys: dict[str, tuple[str, str]] = {}
        for key, item in wanted.items():
            attrs = dict(item.get("attributes") or {})
            instrument_key = (
                str(attrs.get("market") or "").strip().upper(),
                str(attrs.get("ticker") or "").strip().upper(),
            )
            if not all(instrument_key):
                continue
            entity_instrument_keys[key] = instrument_key
            instruments.setdefault(instrument_key, item)

        now = time.monotonic()
        refresh_due = (
            not self._history_cache
            or now - self._history_last_refresh >= HISTORY_REFRESH_SECONDS
            or any(key not in self._history_cache for key in instruments)
        )
        if refresh_due and instruments:
            semaphore = asyncio.Semaphore(4)
            results = await asyncio.gather(*[
                self._fetch_history(semaphore, instrument_key, item)
                for instrument_key, item in instruments.items()
                if instrument_key not in self._history_cache
                or now - self._history_last_refresh >= HISTORY_REFRESH_SECONDS
            ])
            for instrument_key, history in results:
                if history is not None:
                    self._history_cache[instrument_key] = history
            self._history_last_refresh = now

        for instrument_key in list(self._history_cache):
            if instrument_key not in instruments:
                self._history_cache.pop(instrument_key, None)

        for key, item in wanted.items():
            attrs = dict(item.get("attributes") or {})
            instrument_key = entity_instrument_keys.get(key)
            history = self._history_cache.get(instrument_key) or {
                "items": [], "count": 0, "count_total": 0,
                "source": "", "period": HISTORY_PERIOD,
            }
            attrs["price_history"] = list(history["items"])
            attrs["price_history_count"] = int(history["count"])
            attrs["price_history_count_total"] = int(history["count_total"])
            attrs["price_history_source"] = str(history["source"])
            attrs["price_history_period"] = str(history["period"])
            item["attributes"] = attrs


    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            payload = await self._read_json(self.endpoint)
        except UpdateFailed:
            raise
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise UpdateFailed(f"Błąd połączenia z Inwestorem: {exc}") from exc
        if payload.get("status") != "ok":
            raise UpdateFailed("Endpoint /entities nie zwrócił status=ok.")
        try:
            entities = _entity_map(payload)
        except ValueError as exc:
            raise UpdateFailed(str(exc)) from exc

        previous_data = getattr(self, "data", None)

        # HA9c: fetch the safe HA9a buy-signal projection independently.
        # A temporary failure must not make all pre-existing HA8 entities
        # unavailable; preserve the previous buy-signal sensor when possible.
        try:
            buy_payload = await self._read_json(self.buy_signals_endpoint)
            entities["inwestor_buy_signals"] = _buy_signal_entity(buy_payload)
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_buy_signals")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_buy_signals"] = dict(previous)
            _LOGGER.warning("HA9c buy-signals refresh failed: %s", exc)

        await self._process_buy_signal_events()

        # Report projections are isolated: one failing endpoint must not
        # suppress the other report sensors.
        try:
            report_payload = await self._read_json(self.report_notifications_endpoint)
            entities["inwestor_report_notifications"] = _report_notifications_entity(report_payload)
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_report_notifications")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_report_notifications"] = dict(previous)
            _LOGGER.warning("HA10b report-notifications refresh failed: %s", exc)

        try:
            recent_reports_payload = await self._read_json(
                f"{self.recent_reports_endpoint}?limit=10"
            )
            entities["inwestor_recent_reports"] = _recent_reports_entity(
                recent_reports_payload
            )
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_recent_reports")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_recent_reports"] = dict(previous)
            _LOGGER.warning("HA11a recent-reports refresh failed: %s", exc)

        try:
            upcoming_reports_payload = await self._read_json(
                f"{self.upcoming_reports_endpoint}?days=7"
            )
            entities["inwestor_upcoming_reports"] = _upcoming_reports_entity(
                upcoming_reports_payload
            )
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_upcoming_reports")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_upcoming_reports"] = dict(previous)
            _LOGGER.warning("HA11b upcoming-reports refresh failed: %s", exc)

        try:
            system_payload = await self._read_json(self.system_alerts_endpoint)
            entities["inwestor_system_status"] = _system_dashboard_entity(system_payload)
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_system_status")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_system_status"] = dict(previous)
            _LOGGER.warning("HA13a system-alerts refresh failed: %s", exc)

        try:
            dividend_payload = await self._read_json(
                f"{self.dividend_calendar_endpoint}?days=60"
            )
            entities["inwestor_dividend_calendar"] = _dividend_calendar_entity(
                dividend_payload
            )
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            previous = (
                previous_data.get("inwestor_dividend_calendar")
                if isinstance(previous_data, dict)
                else None
            )
            if isinstance(previous, dict):
                entities["inwestor_dividend_calendar"] = dict(previous)
            _LOGGER.warning("HA12b.2 dividend-calendar refresh failed: %s", exc)

        try:
            await self._process_report_events()
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            _LOGGER.warning("HA10c report-events refresh failed: %s", exc)

        try:
            await self._process_dividend_events()
        except (UpdateFailed, aiohttp.ClientError, TimeoutError, ValueError, TypeError) as exc:
            _LOGGER.warning("HA12c.2 dividend-events refresh failed: %s", exc)

        await self._enrich_history(entities)
        return entities
