from __future__ import annotations
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import AuthLoginRequest, AuthLoginResponse, AuthLogoutResponse, AuthUserResponse
from app.core.services.identity import IdentityError, InvalidCredentialsError, SessionNotFoundError, UserNotFoundError

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

def _error(exc: Exception) -> None:
    if isinstance(exc, (InvalidCredentialsError, SessionNotFoundError, UserNotFoundError)):
        raise HTTPException(status_code=401, detail=str(exc), headers={"WWW-Authenticate": "Session"}) from exc
    if isinstance(exc, IdentityError):
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    raise exc

def _user(data: dict) -> AuthUserResponse:
    return AuthUserResponse(**data)

@router.post("/login", response_model=AuthLoginResponse, summary="Zaloguj użytkownika",
    description="Weryfikuje dane logowania, tworzy sesję serwerową i zapisuje token w HttpOnly cookie.",
    response_description="Dane użytkownika i sesji.", operation_id="auth.login")
def login(body: AuthLoginRequest, request: Request, response: Response,
          api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthLoginResponse:
    settings = request.app.state.settings
    hours = settings.auth_remember_session_hours if body.remember_me else settings.auth_session_hours
    try:
        result = api.auth_login(
            username=body.username,
            password=body.password,
            duration_hours=hours,
            client_name=body.client_name,
            remote_address=request.client.host if request.client else "",
            user_agent=request.headers.get("user-agent", ""),
        )
    except Exception as exc:
        _error(exc)
        raise AssertionError
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=result["token"],
        max_age=hours * 3600,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        path="/",
    )
    return AuthLoginResponse(
        status="authenticated",
        user=_user(result["user"]),
        expires_at=result["session"]["expires_at"],
        session_id=result["session"]["id"],
    )

@router.post("/logout", response_model=AuthLogoutResponse, summary="Wyloguj użytkownika",
    description="Unieważnia sesję serwerową i usuwa cookie.",
    response_description="Potwierdzenie wylogowania.", operation_id="auth.logout")
def logout(request: Request, response: Response,
           api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthLogoutResponse:
    settings = request.app.state.settings
    token = request.cookies.get(settings.auth_cookie_name)
    if token:
        try:
            api.auth_logout(token)
        except (InvalidCredentialsError, SessionNotFoundError):
            pass
    response.delete_cookie(key=settings.auth_cookie_name, path="/")
    return AuthLogoutResponse(status="logged_out")

@router.get("/me", response_model=AuthUserResponse, summary="Pobierz bieżącego użytkownika",
    description="Zwraca użytkownika przypisanego do aktywnej sesji.",
    response_description="Dane użytkownika.", operation_id="auth.me")
def me(request: Request, api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthUserResponse:
    settings = request.app.state.settings
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Brak aktywnej sesji.")
    try:
        result = api.auth_resolve(token)
    except Exception as exc:
        _error(exc)
        raise AssertionError
    return _user(result["user"])
