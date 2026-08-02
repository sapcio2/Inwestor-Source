from __future__ import annotations

import unittest
from unittest.mock import AsyncMock

from app.backend.authorization import CurrentIdentity
from app.backend.websocket import (
    WebSocketCapacityError,
    WebSocketManager,
    websocket_message,
)


def identity(user_id: int = 1, session_id: int = 10) -> CurrentIdentity:
    return CurrentIdentity(
        session={"id": session_id},
        user={
            "id": user_id,
            "username": f"user-{user_id}",
            "display_name": f"User {user_id}",
            "role": "USER",
            "enabled": True,
        },
    )


class WebSocketManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejects_invalid_capacity(self) -> None:
        with self.assertRaises(ValueError):
            WebSocketManager(max_connections=0)

    async def test_connect_accepts_and_registers(self) -> None:
        socket = AsyncMock()
        manager = WebSocketManager(max_connections=2)
        connection = await manager.connect(socket, identity())
        socket.accept.assert_awaited_once()
        self.assertEqual(await manager.connection_count(), 1)
        self.assertEqual(connection.user_id, 1)
        self.assertEqual(connection.session_id, 10)
        message = socket.send_json.await_args.args[0]
        self.assertEqual(message["type"], "system.connected")

    async def test_disconnect_removes_connection(self) -> None:
        socket = AsyncMock()
        manager = WebSocketManager()
        connection = await manager.connect(socket, identity())
        self.assertTrue(await manager.disconnect(connection))
        self.assertEqual(await manager.connection_count(), 0)
        self.assertFalse(await manager.disconnect(connection.id))

    async def test_capacity_limit_is_enforced(self) -> None:
        manager = WebSocketManager(max_connections=1)
        await manager.connect(AsyncMock(), identity())
        with self.assertRaises(WebSocketCapacityError):
            await manager.connect(AsyncMock(), identity(2, 20))

    async def test_broadcast_delivers_to_all(self) -> None:
        first = AsyncMock()
        second = AsyncMock()
        manager = WebSocketManager()
        await manager.connect(first, identity(1, 10))
        await manager.connect(second, identity(2, 20))
        first.send_json.reset_mock()
        second.send_json.reset_mock()
        message = websocket_message("test.event")
        self.assertEqual(await manager.broadcast(message), 2)
        first.send_json.assert_awaited_once_with(message)
        second.send_json.assert_awaited_once_with(message)

    async def test_broadcast_can_target_user(self) -> None:
        first = AsyncMock()
        second = AsyncMock()
        manager = WebSocketManager()
        await manager.connect(first, identity(1, 10))
        await manager.connect(second, identity(2, 20))
        first.send_json.reset_mock()
        second.send_json.reset_mock()
        message = websocket_message("test.private")
        self.assertEqual(
            await manager.broadcast(message, user_id=2),
            1,
        )
        first.send_json.assert_not_awaited()
        second.send_json.assert_awaited_once_with(message)

    async def test_failed_send_removes_connection(self) -> None:
        socket = AsyncMock()
        manager = WebSocketManager()
        connection = await manager.connect(socket, identity())
        socket.send_json.side_effect = RuntimeError("closed")
        self.assertFalse(
            await manager.send(
                connection,
                websocket_message("test.event"),
            )
        )
        self.assertEqual(await manager.connection_count(), 0)

    async def test_close_all_closes_connections(self) -> None:
        first = AsyncMock()
        second = AsyncMock()
        manager = WebSocketManager()
        await manager.connect(first, identity(1, 10))
        await manager.connect(second, identity(2, 20))
        self.assertEqual(await manager.close_all(), 2)
        self.assertEqual(await manager.connection_count(), 0)
        first.close.assert_awaited_once()
        second.close.assert_awaited_once()

    async def test_connections_returns_snapshot(self) -> None:
        manager = WebSocketManager()
        connection = await manager.connect(AsyncMock(), identity())
        self.assertEqual(await manager.connections(), (connection,))


class WebSocketMessageTests(unittest.TestCase):
    def test_message_has_protocol_envelope(self) -> None:
        message = websocket_message(
            "system.pong",
            payload={"request_id": "abc"},
        )
        self.assertEqual(message["version"], 1)
        self.assertEqual(message["type"], "system.pong")
        self.assertEqual(message["payload"], {"request_id": "abc"})
        self.assertTrue(message["timestamp"])
