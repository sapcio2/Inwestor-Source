from __future__ import annotations


class OrderStatus:
    """Centralne definicje statusów zleceń."""

    ACTIVE = "ACTIVE"
    EXECUTED = "EXECUTED"
    CANCELLED = "CANCELLED"

    OPEN = frozenset({
        ACTIVE,
    })

    FINISHED = frozenset({
        EXECUTED,
        CANCELLED,
    })

    ALL = frozenset({
        ACTIVE,
        EXECUTED,
        CANCELLED,
    })


def normalize_order_status(status: object) -> str:
    """Normalizuje status do zapisu wielkimi literami."""

    return str(status or "").strip().upper()


def is_active_order(status: object) -> bool:
    """Zwraca True dla aktywnego zlecenia."""

    return normalize_order_status(status) == OrderStatus.ACTIVE


def is_open_order(status: object) -> bool:
    """Zwraca True dla statusu otwartego."""

    return normalize_order_status(status) in OrderStatus.OPEN


def is_finished_order(status: object) -> bool:
    """Zwraca True dla zakończonego albo anulowanego zlecenia."""

    return normalize_order_status(status) in OrderStatus.FINISHED


def is_known_order_status(status: object) -> bool:
    """Sprawdza, czy status jest obsługiwany przez aplikację."""

    return normalize_order_status(status) in OrderStatus.ALL
