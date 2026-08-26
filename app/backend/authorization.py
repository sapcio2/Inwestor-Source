from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any, Callable

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyCookie, HTTPAuthorizationCredentials, HTTPBearer

from app.backend.dependencies import BackendAPI, get_backend_api
from app.core.services.identity import (
    InvalidCredentialsError,
    SessionNotFoundError,
    UserNotFoundError,
    UserRole,
)

cookie_auth = APIKeyCookie(
    name="inwestor_session",
    scheme_name="CookieAuth",
    description="Sesja Inwestora 5.0 przechowywana w HttpOnly cookie.",
    auto_error=False,
)

bearer_auth = HTTPBearer(
    scheme_name="BearerAuth",
    description="Długowieczny token API Inwestora 5.0, np. dla Home Assistant.",
    auto_error=False,
)

@dataclass(frozen=True, slots=True)
class CurrentIdentity:
    session: dict[str, Any]
    user: dict[str, Any]

    @property
    def role(self) -> str:
        return str(self.user.get("role", "")).strip().upper()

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

def _unauthorized(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Session"},
    )

def get_current_identity(
    request: Request,
    token: Annotated[str | None, Security(cookie_auth)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
    bearer: Annotated[HTTPAuthorizationCredentials | None, Security(bearer_auth)] = None,
) -> CurrentIdentity:
    settings = request.app.state.settings

    if not settings.auth_required:
        return _test_identity()

    if bearer is not None and str(bearer.scheme).lower() == "bearer":
        try:
            result = api.auth_resolve_api_token(bearer.credentials)
        except (InvalidCredentialsError, SessionNotFoundError, UserNotFoundError) as error:
            raise _unauthorized(str(error)) from error
    else:
        token = request.cookies.get(settings.auth_cookie_name)
        if not token:
            raise _unauthorized("Brak aktywnej sesji lub tokenu API.")
        try:
            result = api.auth_resolve(token)
        except (InvalidCredentialsError, SessionNotFoundError, UserNotFoundError) as error:
            raise _unauthorized(str(error)) from error

    user = dict(result["user"])
    if not bool(user.get("enabled", False)):
        raise _unauthorized("Konto użytkownika jest wyłączone.")

    return CurrentIdentity(
        session=dict(result["session"]),
        user=user,
    )

def require_roles(*roles: UserRole | str) -> Callable[..., CurrentIdentity]:
    allowed = {
        role.value if isinstance(role, UserRole) else str(role).strip().upper()
        for role in roles
    }
    if not allowed:
        raise ValueError("Wymagana jest co najmniej jedna rola.")

    def dependency(
        identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    ) -> CurrentIdentity:
        if identity.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Brak uprawnień do wykonania tej operacji.",
            )
        return identity

    return dependency

authenticated_user = get_current_identity
investment_writer = require_roles(UserRole.ADMIN, UserRole.USER)
administrator = require_roles(UserRole.ADMIN)
