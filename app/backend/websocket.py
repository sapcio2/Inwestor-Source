from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
import secrets
from typing import Any

from fastapi import WebSocket
from starlette.websockets import WebSocketDisconnect

from app.backend.authorization import CurrentIdentity
from app.core.services.identity import (
    InvalidCredentialsError,
    SessionNotFoundError,
    UserNotFoundError,
    UserRole,
)

WEBSOCKET_PROTOCOL_VERSION = 1
WEBSOCKET_UNAUTHORIZED_CODE = 4401
WEBSOCKET_CAPACITY_CODE = 4429
WEBSOCKET_SHUTDOWN_CODE = 1012


class WebSocketAuthenticationError(ValueError):
    pass


class WebSocketCapacityError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class WebSocketConnection:
    id: str
    websocket: WebSocket
    identity: CurrentIdentity
    connected_at: str

    @property
    def user_id(self) -> int:
        return int(self.identity.user["id"])

    @property
    def session_id(self) -> int:
        return int(self.identity.session["id"])


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def websocket_message(
    message_type: str,
    *,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "version": WEBSOCKET_PROTOCOL_VERSION,
        "type": str(message_type),
        "timestamp": utc_now(),
        "payload": dict(payload or {}),
    }


def _test_identity() -> CurrentIdentity:
    return CurrentIdentity(
        session={"id": 0, "test_bypass": True},
        user={
            "id": 0,
            "username": "test-admin",
            "display_name": "Test Administrator",
            "role": UserRole.ADMIN.value,
            "enabled": True,
            "must_change_password": False,
            "created_at": "",
            "updated_at": "",
            "last_login_at": "",
        },
    )


def resolve_websocket_identity(websocket: WebSocket) -> CurrentIdentity:
    settings = websocket.app.state.settings
    if not settings.auth_required:
        return _test_identity()

    token = websocket.cookies.get(settings.auth_cookie_name)
    if not token:
        raise WebSocketAuthenticationError("Brak aktywnej sesji.")

    api = websocket.app.state.api_factory()
    try:
        try:
            result = api.auth_resolve(token)
        except (
            InvalidCredentialsError,
            SessionNotFoundError,
            UserNotFoundError,
        ) as error:
            raise WebSocketAuthenticationError(str(error)) from error

        user = dict(result["user"])
        if not bool(user.get("enabled", False)):
            raise WebSocketAuthenticationError(
                "Konto użytkownika jest wyłączone."
            )
        return CurrentIdentity(
            session=dict(result["session"]),
            user=user,
        )
    finally:
        api.close()


class WebSocketManager:
    def __init__(self, *, max_connections: int = 100) -> None:
        if int(max_connections) < 1:
            raise ValueError("Limit połączeń WebSocket musi być dodatni.")
        self.max_connections = int(max_connections)
        self._connections: dict[str, WebSocketConnection] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        websocket: WebSocket,
        identity: CurrentIdentity,
    ) -> WebSocketConnection:
        async with self._lock:
            if len(self._connections) >= self.max_connections:
                raise WebSocketCapacityError(
                    "Osiągnięto limit połączeń WebSocket."
                )
            await websocket.accept()
            connection = WebSocketConnection(
                id=secrets.token_urlsafe(12),
                websocket=websocket,
                identity=identity,
                connected_at=utc_now(),
            )
            self._connections[connection.id] = connection

        await self.send(
            connection,
            websocket_message(
                "system.connected",
                payload={
                    "connection_id": connection.id,
                    "user_id": connection.user_id,
                    "session_id": connection.session_id,
                },
            ),
        )
        return connection

    async def disconnect(
        self,
        connection: WebSocketConnection | str,
    ) -> bool:
        connection_id = (
            connection.id
            if isinstance(connection, WebSocketConnection)
            else str(connection)
        )
        async with self._lock:
            return self._connections.pop(connection_id, None) is not None

    async def send(
        self,
        connection: WebSocketConnection,
        message: dict[str, Any],
    ) -> bool:
        try:
            await connection.websocket.send_json(message)
            return True
        except (WebSocketDisconnect, RuntimeError):
            await self.disconnect(connection)
            return False

    async def broadcast(
        self,
        message: dict[str, Any],
        *,
        user_id: int | None = None,
    ) -> int:
        async with self._lock:
            connections = list(self._connections.values())
        if user_id is not None:
            connections = [
                item for item in connections
                if item.user_id == int(user_id)
            ]
        delivered = 0
        for connection in connections:
            if await self.send(connection, message):
                delivered += 1
        return delivered

    async def close_all(
        self,
        *,
        code: int = WEBSOCKET_SHUTDOWN_CODE,
        reason: str = "Backend jest zatrzymywany.",
    ) -> int:
        async with self._lock:
            connections = list(self._connections.values())
            self._connections.clear()

        closed = 0
        for connection in connections:
            try:
                await connection.websocket.close(
                    code=int(code),
                    reason=str(reason),
                )
                closed += 1
            except RuntimeError:
                pass
        return closed

    async def connection_count(self) -> int:
        async with self._lock:
            return len(self._connections)

    async def connections(self) -> tuple[WebSocketConnection, ...]:
        async with self._lock:
            return tuple(self._connections.values())
