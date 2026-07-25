"""
Central definitions of dashboard refresh events.
"""

from __future__ import annotations


class RefreshEvent:
    DEFAULT = "default"
    ORDERS_CHANGED = "orders_changed"
    XTB_IMPORT = "xtb_import"
    QUOTES_UPDATED = "quotes_updated"


def normalize_refresh_event(event: str | None) -> str:
    if not event:
        return RefreshEvent.DEFAULT

    value = str(event).strip().lower()

    known = {
        RefreshEvent.DEFAULT,
        RefreshEvent.ORDERS_CHANGED,
        RefreshEvent.XTB_IMPORT,
        RefreshEvent.QUOTES_UPDATED,
    }

    if value in known:
        return value

    return RefreshEvent.DEFAULT
