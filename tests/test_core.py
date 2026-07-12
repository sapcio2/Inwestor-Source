from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.core.event_bus import EventBus
from app.core.task_queue import BackgroundTaskQueue
from app.plugins.registry import PluginInfo, PluginRegistry


class EventBusTests(unittest.TestCase):
    def test_publish(self):
        bus = EventBus()
        received = []
        bus.subscribe("sample", received.append)
        event = bus.publish("sample", value=7)
        self.assertEqual(event.payload["value"], 7)
        self.assertEqual(len(received), 1)


class TaskQueueTests(unittest.TestCase):
    def test_task_success(self):
        queue = BackgroundTaskQueue(max_workers=1)
        task_id = queue.submit("sum", lambda: 2 + 3)
        future = queue._futures[task_id]
        self.assertEqual(future.result(timeout=3), 5)
        self.assertEqual(queue.get(task_id).status, "SUCCESS")
        queue.shutdown(wait=True)


class PluginRegistryTests(unittest.TestCase):
    def test_register(self):
        registry = PluginRegistry()
        registry.register(
            PluginInfo(
                "test.plugin",
                "Test",
                "Test",
                "1.0",
                True,
                "Plugin testowy",
            )
        )
        self.assertIsNotNone(registry.get("test.plugin"))
        self.assertEqual(len(registry.list_plugins()), 1)


if __name__ == "__main__":
    unittest.main()
