from __future__ import annotations

import unittest

from app.core.event_bus import EventBus
from app.core.task_queue import BackgroundTaskQueue


class TaskQueueEventContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = EventBus()
        self.events = []
        self.bus.subscribe("*", self.events.append)

    def test_successful_task_contract(self) -> None:
        queue = BackgroundTaskQueue(
            max_workers=1,
            event_bus_instance=self.bus,
        )
        try:
            task_id, future = queue.submit_with_future(
                "success",
                lambda: 42,
            )
            self.assertEqual(future.result(timeout=2), 42)
        finally:
            queue.shutdown(wait=True)

        names = [event.name for event in self.events]
        self.assertIn("task.queued", names)
        self.assertIn("task.started", names)
        self.assertIn("task.finished", names)
        finished = next(
            event for event in self.events
            if event.name == "task.finished"
        )
        self.assertEqual(
            finished.payload["task_id"],
            task_id,
        )
        self.assertEqual(
            finished.payload["status"],
            "SUCCESS",
        )

    def test_failed_task_contract(self) -> None:
        queue = BackgroundTaskQueue(
            max_workers=1,
            event_bus_instance=self.bus,
        )

        def fail():
            raise RuntimeError("boom")

        try:
            task_id, future = queue.submit_with_future(
                "failure",
                fail,
            )
            with self.assertRaises(RuntimeError):
                future.result(timeout=2)
        finally:
            queue.shutdown(wait=True)

        finished = next(
            event for event in self.events
            if (
                event.name == "task.finished"
                and event.payload.get("task_id") == task_id
            )
        )
        self.assertEqual(
            finished.payload["status"],
            "FAILED",
        )
        self.assertEqual(
            finished.payload["error"],
            "boom",
        )
