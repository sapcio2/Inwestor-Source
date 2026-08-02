from __future__ import annotations

import asyncio
import threading
import unittest
from unittest.mock import AsyncMock

from app.backend.websocket_publisher import (
    DEFAULT_EVENT_NAMES,
    WebSocketEventPublisher,
)
from app.core.event_bus import EventBus


class WebSocketEventPublisherTests(
    unittest.IsolatedAsyncioTestCase
):
    async def asyncSetUp(self) -> None:
        self.bus = EventBus()
        self.manager = AsyncMock()
        self.manager.broadcast.return_value = 1
        self.publisher = WebSocketEventPublisher(
            event_bus=self.bus,
            manager=self.manager,
        )

    async def asyncTearDown(self) -> None:
        await self.publisher.stop()

    async def test_default_event_names(self) -> None:
        self.assertEqual(
            DEFAULT_EVENT_NAMES,
            (
                "task.queued",
                "task.started",
                "task.finished",
                "orders.created",
                "orders.updated",
                "orders.executed",
                "orders.cancelled",
                "orders.deleted",
            ),
        )

    async def test_requires_event_name(self) -> None:
        with self.assertRaises(ValueError):
            WebSocketEventPublisher(
                event_bus=self.bus,
                manager=self.manager,
                event_names=[],
            )

    async def test_deduplicates_event_names(self) -> None:
        publisher = WebSocketEventPublisher(
            event_bus=self.bus,
            manager=self.manager,
            event_names=["task.started", "task.started"],
        )
        self.assertEqual(
            publisher.event_names,
            ("task.started",),
        )

    async def test_start_subscribes_handlers(self) -> None:
        self.publisher.start()

        for name in DEFAULT_EVENT_NAMES:
            handlers = self.bus._handlers[name]
            self.assertIn(self.publisher._on_event, handlers)
        self.assertTrue(self.publisher.started)

    async def test_start_is_idempotent(self) -> None:
        self.publisher.start()
        self.publisher.start()

        for name in DEFAULT_EVENT_NAMES:
            handlers = self.bus._handlers[name]
            self.assertEqual(
                handlers.count(self.publisher._on_event),
                1,
            )

    async def test_stop_unsubscribes_handlers(self) -> None:
        self.publisher.start()

        await self.publisher.stop()

        for name in DEFAULT_EVENT_NAMES:
            self.assertNotIn(
                self.publisher._on_event,
                self.bus._handlers[name],
            )
        self.assertFalse(self.publisher.started)

    async def test_stop_is_idempotent(self) -> None:
        await self.publisher.stop()
        await self.publisher.stop()
        self.assertFalse(self.publisher.started)

    async def test_publishes_event_message(self) -> None:
        self.publisher.start()
        self.bus.publish(
            "task.started",
            task_id="abc",
            task_name="Import",
        )

        await asyncio.sleep(0.01)

        self.manager.broadcast.assert_awaited_once()
        message = self.manager.broadcast.await_args.args[0]
        self.assertEqual(message["type"], "event")
        self.assertEqual(
            message["payload"]["event"],
            "task.started",
        )
        self.assertEqual(
            message["payload"]["data"],
            {
                "task_id": "abc",
                "task_name": "Import",
            },
        )
        self.assertTrue(
            message["payload"]["created_at"]
        )

    async def test_ignores_unsubscribed_event(self) -> None:
        self.publisher.start()

        self.bus.publish("orders.changed", order_id=1)
        await asyncio.sleep(0)

        self.manager.broadcast.assert_not_awaited()

    async def test_ignores_events_before_start(self) -> None:
        self.bus.publish("task.started", task_id="abc")
        await asyncio.sleep(0)

        self.manager.broadcast.assert_not_awaited()

    async def test_ignores_events_after_stop(self) -> None:
        self.publisher.start()
        await self.publisher.stop()

        self.bus.publish("task.started", task_id="abc")
        await asyncio.sleep(0)

        self.manager.broadcast.assert_not_awaited()

    async def test_event_from_worker_thread_is_forwarded(self) -> None:
        self.publisher.start()

        worker = threading.Thread(
            target=lambda: self.bus.publish(
                "task.finished",
                task_id="abc",
                status="SUCCESS",
            )
        )
        worker.start()
        worker.join()

        await asyncio.sleep(0.01)

        self.manager.broadcast.assert_awaited_once()
        message = self.manager.broadcast.await_args.args[0]
        self.assertEqual(
            message["payload"]["event"],
            "task.finished",
        )

    async def test_pending_broadcasts_are_finished_on_stop(self) -> None:
        gate = asyncio.Event()

        async def broadcast(_message):
            await gate.wait()
            return 1

        self.manager.broadcast.side_effect = broadcast
        self.publisher.start()
        self.bus.publish("task.queued", task_id="abc")
        await asyncio.sleep(0)

        stop_task = asyncio.create_task(
            self.publisher.stop()
        )
        await asyncio.sleep(0)
        self.assertFalse(stop_task.done())

        gate.set()
        await stop_task
        self.assertFalse(self.publisher._pending)
