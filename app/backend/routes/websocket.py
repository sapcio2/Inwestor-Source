from __future__ import annotations

from typing import Any

from fastapi import APIRouter, WebSocket
from starlette.websockets import WebSocketDisconnect

from app.backend.websocket import (
    WEBSOCKET_CAPACITY_CODE,
    WEBSOCKET_UNAUTHORIZED_CODE,
    WebSocketAuthenticationError,
    WebSocketCapacityError,
    WebSocketConnection,
    WebSocketManager,
    resolve_websocket_identity,
    websocket_message,
)

router = APIRouter(tags=["Realtime"])


def _manager(websocket: WebSocket) -> WebSocketManager:
    return websocket.app.state.websocket_manager


def _request_id(message: dict[str, Any]) -> str:
    value = message.get("id", "")
    return str(value) if value is not None else ""


@router.websocket("/api/v1/ws", name="realtime.websocket")
async def websocket_endpoint(websocket: WebSocket) -> None:
    try:
        identity = resolve_websocket_identity(websocket)
    except WebSocketAuthenticationError as error:
        await websocket.close(
            code=WEBSOCKET_UNAUTHORIZED_CODE,
            reason=str(error),
        )
        return

    manager = _manager(websocket)
    connection: WebSocketConnection | None = None
    try:
        try:
            connection = await manager.connect(websocket, identity)
        except WebSocketCapacityError as error:
            await websocket.close(
                code=WEBSOCKET_CAPACITY_CODE,
                reason=str(error),
            )
            return

        while True:
            message = await websocket.receive_json()
            if not isinstance(message, dict):
                await manager.send(
                    connection,
                    websocket_message(
                        "system.error",
                        payload={
                            "code": "invalid_message",
                            "detail": "Wiadomość musi być obiektem JSON.",
                        },
                    ),
                )
                continue

            message_type = str(message.get("type", "")).strip().lower()
            if message_type in {"ping", "system.ping"}:
                await manager.send(
                    connection,
                    websocket_message(
                        "system.pong",
                        payload={"request_id": _request_id(message)},
                    ),
                )
                continue

            await manager.send(
                connection,
                websocket_message(
                    "system.error",
                    payload={
                        "code": "unsupported_message",
                        "detail": (
                            "Nieobsługiwany typ wiadomości: "
                            f"{message_type or '<pusty>'}."
                        ),
                        "request_id": _request_id(message),
                    },
                ),
            )
    except WebSocketDisconnect:
        pass
    finally:
        if connection is not None:
            await manager.disconnect(connection)
