from __future__ import annotations

import asyncio
from collections.abc import Iterable
from typing import Any

from app.backend.websocket import WebSocketManager, websocket_message
from app.core.event_bus import Event, EventBus


DEFAULT_EVENT_NAMES = (
    "task.queued",
    "task.started",
    "task.finished",
    "orders.created",
    "orders.updated",
    "orders.executed",
    "orders.cancelled",
    "orders.deleted",
)


class WebSocketEventPublisher:
    """Bridges synchronous EventBus events into the FastAPI event loop."""

    def __init__(
        self,
        *,
        event_bus: EventBus,
        manager: WebSocketManager,
        event_names: Iterable[str] = DEFAULT_EVENT_NAMES,
    ) -> None:
        names = tuple(
            dict.fromkeys(
                str(name).strip()
                for name in event_names
                if str(name).strip()
            )
        )
        if not names:
            raise ValueError(
                "Publisher WebSocket wymaga co najmniej jednego zdarzenia."
            )

        self.event_bus = event_bus
        self.manager = manager
        self.event_names = names
        self._loop: asyncio.AbstractEventLoop | None = None
        self._started = False
        self._pending: set[asyncio.Task[int]] = set()

    @property
    def started(self) -> bool:
        return self._started

    def start(
        self,
        loop: asyncio.AbstractEventLoop | None = None,
    ) -> None:
        if self._started:
            return

        self._loop = loop or asyncio.get_running_loop()
        for name in self.event_names:
            self.event_bus.subscribe(name, self._on_event)
        self._started = True

    async def stop(self) -> None:
        if not self._started:
            return

        for name in self.event_names:
            self.event_bus.unsubscribe(name, self._on_event)
        self._started = False
        self._loop = None

        pending = tuple(self._pending)
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        self._pending.clear()

    def _on_event(self, event: Event) -> None:
        loop = self._loop
        if not self._started or loop is None or loop.is_closed():
            return

        message = self._message(event)
        loop.call_soon_threadsafe(self._schedule_broadcast, message)

    def _schedule_broadcast(
        self,
        message: dict[str, Any],
    ) -> None:
        if not self._started:
            return

        task = asyncio.create_task(
            self.manager.broadcast(message)
        )
        self._pending.add(task)
        task.add_done_callback(self._pending.discard)

    @staticmethod
    def _message(event: Event) -> dict[str, Any]:
        return websocket_message(
            "event",
            payload={
                "event": event.name,
                "created_at": event.created_at,
                "data": dict(event.payload),
            },
        )
