from __future__ import annotations

import unittest

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError


class FakeAPI:
    def __init__(self, *, result=None, error=None) -> None:
        self.result = result
        self.error = error
        self.closed = False
        self.tokens = []

    def auth_resolve(self, token: str) -> dict:
        self.tokens.append(token)
        if self.error is not None:
            raise self.error
        if self.result is None:
            raise AssertionError("Missing fake auth result.")
        return self.result

    def close(self) -> None:
        self.closed = True


def auth_result(*, enabled: bool = True) -> dict:
    return {
        "session": {"id": 42},
        "user": {
            "id": 7,
            "username": "tester",
            "display_name": "Tester",
            "role": "USER",
            "enabled": enabled,
            "must_change_password": False,
            "created_at": "",
            "updated_at": "",
            "last_login_at": "",
        },
    }


class WebSocketEndpointTests(unittest.TestCase):
    def test_connects_when_auth_is_disabled(self) -> None:
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                message = websocket.receive_json()
        self.assertEqual(message["type"], "system.connected")
        self.assertEqual(message["payload"]["user_id"], 0)

    def test_ping_returns_pong(self) -> None:
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                websocket.receive_json()
                websocket.send_json({"type": "ping", "id": "ping-1"})
                message = websocket.receive_json()
        self.assertEqual(message["type"], "system.pong")
        self.assertEqual(message["payload"]["request_id"], "ping-1")

    def test_system_ping_is_supported(self) -> None:
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                websocket.receive_json()
                websocket.send_json({"type": "system.ping"})
                message = websocket.receive_json()
        self.assertEqual(message["type"], "system.pong")

    def test_unknown_message_returns_error(self) -> None:
        app = create_app(
            settings=BackendSettings(auth_required=False),
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            with client.websocket_connect("/api/v1/ws") as websocket:
                websocket.receive_json()
                websocket.send_json({"type": "unknown", "id": "x"})
                message = websocket.receive_json()
        self.assertEqual(message["type"], "system.error")
        self.assertEqual(
            message["payload"]["code"],
            "unsupported_message",
        )

    def test_missing_session_is_rejected(self) -> None:
        app = create_app(
            settings=BackendSettings(auth_required=True),
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            with self.assertRaises(WebSocketDisconnect) as captured:
                with client.websocket_connect("/api/v1/ws"):
                    pass
        self.assertEqual(captured.exception.code, 4401)

    def test_valid_cookie_authenticates(self) -> None:
        fake = FakeAPI(result=auth_result())
        app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=lambda: fake,
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            client.cookies.set("inwestor_session", "valid-token")
            with client.websocket_connect("/api/v1/ws") as websocket:
                message = websocket.receive_json()
        self.assertEqual(message["payload"]["user_id"], 7)
        self.assertEqual(message["payload"]["session_id"], 42)
        self.assertEqual(fake.tokens, ["valid-token"])
        self.assertTrue(fake.closed)

    def test_invalid_cookie_is_rejected(self) -> None:
        fake = FakeAPI(
            error=InvalidCredentialsError("Sesja wygasła.")
        )
        app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=lambda: fake,
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            client.cookies.set("inwestor_session", "expired-token")
            with self.assertRaises(WebSocketDisconnect) as captured:
                with client.websocket_connect("/api/v1/ws"):
                    pass
        self.assertEqual(captured.exception.code, 4401)
        self.assertTrue(fake.closed)

    def test_disabled_user_is_rejected(self) -> None:
        fake = FakeAPI(result=auth_result(enabled=False))
        app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=lambda: fake,
            initialize_runtime=False,
        )
        with TestClient(app) as client:
            client.cookies.set("inwestor_session", "disabled-user")
            with self.assertRaises(WebSocketDisconnect) as captured:
                with client.websocket_connect("/api/v1/ws"):
                    pass
        self.assertEqual(captured.exception.code, 4401)
