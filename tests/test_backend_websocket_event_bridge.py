from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.event_bus import EventBus


class WebSocketEventBridgeIntegrationTests(unittest.TestCase):
    def test_event_bus_event_reaches_websocket_client(self) -> None:
        bus = EventBus()
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
            event_bus_instance=bus,
        )

        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                connected = websocket.receive_json()
                self.assertEqual(
                    connected["type"],
                    "system.connected",
                )

                bus.publish(
                    "task.finished",
                    task_id="task-1",
                    task_name="Import XTB",
                    status="SUCCESS",
                )
                message = websocket.receive_json()

        self.assertEqual(message["type"], "event")
        self.assertEqual(
            message["payload"]["event"],
            "task.finished",
        )
        self.assertEqual(
            message["payload"]["data"]["task_id"],
            "task-1",
        )
        self.assertEqual(
            message["payload"]["data"]["status"],
            "SUCCESS",
        )

    def test_publisher_is_started_and_stopped_by_lifespan(self) -> None:
        bus = EventBus()
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
            event_bus_instance=bus,
        )
        publisher = app.state.websocket_publisher

        self.assertFalse(publisher.started)
        with TestClient(app):
            self.assertTrue(publisher.started)
            for name in publisher.event_names:
                self.assertIn(
                    publisher._on_event,
                    bus._handlers[name],
                )

        self.assertFalse(publisher.started)
        for name in publisher.event_names:
            self.assertNotIn(
                publisher._on_event,
                bus._handlers[name],
            )

    def test_multiple_app_instances_do_not_share_subscriptions(self) -> None:
        first_bus = EventBus()
        second_bus = EventBus()
        first = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
            event_bus_instance=first_bus,
        )
        second = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
            event_bus_instance=second_bus,
        )

        with TestClient(first), TestClient(second):
            self.assertTrue(
                first.state.websocket_publisher.started
            )
            self.assertTrue(
                second.state.websocket_publisher.started
            )
            self.assertEqual(
                len(first_bus._handlers["task.started"]),
                1,
            )
            self.assertEqual(
                len(second_bus._handlers["task.started"]),
                1,
            )
