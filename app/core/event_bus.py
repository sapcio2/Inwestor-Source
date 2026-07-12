from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from threading import RLock
from typing import Any, Callable


@dataclass(frozen=True)
class Event:
    name: str
    payload: dict[str, Any]
    created_at: str


class EventBus:
    """Small thread-safe event bus for communication between modules."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[Event], None]]] = defaultdict(list)
        self._lock = RLock()

    def subscribe(self, name: str, handler: Callable[[Event], None]) -> None:
        with self._lock:
            if handler not in self._handlers[name]:
                self._handlers[name].append(handler)

    def unsubscribe(self, name: str, handler: Callable[[Event], None]) -> None:
        with self._lock:
            if handler in self._handlers.get(name, []):
                self._handlers[name].remove(handler)

    def publish(self, name: str, **payload: Any) -> Event:
        event = Event(
            name=name,
            payload=dict(payload),
            created_at=datetime.now().isoformat(timespec="seconds"),
        )
        with self._lock:
            handlers = list(self._handlers.get(name, []))
            handlers += list(self._handlers.get("*", []))

        for handler in handlers:
            try:
                handler(event)
            except Exception:
                # Event handlers must not stop the main workflow.
                continue
        return event


event_bus = EventBus()
