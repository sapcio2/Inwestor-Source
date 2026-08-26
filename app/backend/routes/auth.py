from __future__ import annotations
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from app.backend.authorization import CurrentIdentity, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import (
    AuthLoginRequest,
    AuthLoginResponse,
    AuthApiTokenCreateRequest,
    AuthApiTokenResponse,
    AuthApiTokenCreateResponse,
    AuthApiTokenListResponse,
    AuthApiTokenMutationResponse,
    AuthLogoutAllResponse,
    AuthLogoutResponse,
    OwnPasswordChangeRequest,
    PasswordChangedResponse,
    AuthRotateResponse,
    AuthSessionListResponse,
    AuthSessionMutationResponse,
    AuthSessionResponse,
    AuthUserResponse,
)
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
def me(
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
) -> AuthUserResponse:
    return _user(identity.user)


def _session_response(
    data: dict,
    *,
    current_session_id: int,
) -> AuthSessionResponse:
    return AuthSessionResponse(
        **data,
        current=int(data["id"]) == int(current_session_id),
    )


@router.get(
    "/sessions",
    response_model=AuthSessionListResponse,
    summary="Pobierz aktywne sesje",
    description="Zwraca aktywne sesje bieżącego użytkownika.",
    response_description="Lista aktywnych sesji.",
    operation_id="auth.sessions.list",
)
def list_sessions(
    identity: Annotated[
        CurrentIdentity,
        Depends(get_current_identity),
    ],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> AuthSessionListResponse:
    user_id = int(identity.user["id"])
    current_session_id = int(identity.session["id"])
    items = [
        _session_response(
            item,
            current_session_id=current_session_id,
        )
        for item in api.auth_sessions(user_id)
    ]
    return AuthSessionListResponse(
        total=len(items),
        items=items,
    )


@router.delete(
    "/sessions/{session_id}",
    response_model=AuthSessionMutationResponse,
    summary="Wyloguj wskazane urządzenie",
    description="Unieważnia wskazaną sesję bieżącego użytkownika.",
    response_description="Potwierdzenie unieważnienia sesji.",
    operation_id="auth.sessions.revoke",
)
def revoke_session(
    session_id: int,
    request: Request,
    response: Response,
    identity: Annotated[
        CurrentIdentity,
        Depends(get_current_identity),
    ],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> AuthSessionMutationResponse:
    user_id = int(identity.user["id"])
    current_session_id = int(identity.session["id"])
    try:
        api.auth_revoke_session(user_id, session_id)
    except Exception as exc:
        _error(exc)
        raise AssertionError

    is_current = int(session_id) == current_session_id
    if is_current:
        settings = request.app.state.settings
        response.delete_cookie(
            key=settings.auth_cookie_name,
            path="/",
        )

    return AuthSessionMutationResponse(
        status="revoked",
        session_id=int(session_id),
        current_session_revoked=is_current,
    )


@router.post(
    "/logout-all",
    response_model=AuthLogoutAllResponse,
    summary="Wyloguj pozostałe lub wszystkie urządzenia",
    description=(
        "Domyślnie zachowuje bieżącą sesję. "
        "Parametr keep_current=false wylogowuje także bieżące urządzenie."
    ),
    response_description="Liczba unieważnionych sesji.",
    operation_id="auth.sessions.logout_all",
)
def logout_all(
    request: Request,
    response: Response,
    identity: Annotated[
        CurrentIdentity,
        Depends(get_current_identity),
    ],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
    keep_current: bool = True,
) -> AuthLogoutAllResponse:
    user_id = int(identity.user["id"])
    current_session_id = int(identity.session["id"])
    revoked_count = api.auth_logout_all(
        user_id,
        except_session_id=(
            current_session_id
            if keep_current
            else None
        ),
    )
    if not keep_current:
        settings = request.app.state.settings
        response.delete_cookie(
            key=settings.auth_cookie_name,
            path="/",
        )

    return AuthLogoutAllResponse(
        status="logged_out_all",
        revoked_count=int(revoked_count),
        kept_current=bool(keep_current),
    )


@router.post(
    "/rotate",
    response_model=AuthRotateResponse,
    summary="Obróć token bieżącej sesji",
    description="Zastępuje token bieżącej sesji nowym tokenem.",
    response_description="Sesja po rotacji tokenu.",
    operation_id="auth.sessions.rotate",
)
def rotate_session(
    request: Request,
    response: Response,
    identity: Annotated[
        CurrentIdentity,
        Depends(get_current_identity),
    ],
    api: Annotated[
        BackendAPI,
        Depends(get_backend_api),
    ],
) -> AuthRotateResponse:
    settings = request.app.state.settings
    token = request.cookies.get(settings.auth_cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Brak aktywnej sesji.",
        )
    try:
        result = api.auth_rotate(token)
    except Exception as exc:
        _error(exc)
        raise AssertionError

    response.set_cookie(
        key=settings.auth_cookie_name,
        value=result["token"],
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite="lax",
        path="/",
    )

    return AuthRotateResponse(
        status="rotated",
        session=_session_response(
            result["session"],
            current_session_id=int(identity.session["id"]),
        ),
    )



@router.post(
    "/change-password",
    response_model=PasswordChangedResponse,
    summary="Zmień własne hasło",
    description="Weryfikuje obecne hasło, ustawia nowe i unieważnia wszystkie sesje.",
    response_description="Potwierdzenie zmiany hasła.",
    operation_id="auth.change_password",
)
def change_password(
    body: OwnPasswordChangeRequest,
    request: Request,
    response: Response,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> PasswordChangedResponse:
    try:
        api.auth_change_own_password(
            int(identity.user["id"]),
            current_password=body.current_password,
            new_password=body.new_password,
        )
    except Exception as error:
        _error(error)
        raise AssertionError
    settings = request.app.state.settings
    response.delete_cookie(key=settings.auth_cookie_name, path="/")
    return PasswordChangedResponse(status="password_changed")


@router.get(
    "/api-tokens",
    response_model=AuthApiTokenListResponse,
    summary="Pobierz własne tokeny API",
    description="Zwraca metadane tokenów API bieżącego użytkownika. Sekret tokenu nie jest zwracany.",
    response_description="Lista tokenów API bieżącego użytkownika.",
    operation_id="auth.api_tokens.list",
)
def list_api_tokens(identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthApiTokenListResponse:
    items=[AuthApiTokenResponse(**item) for item in api.auth_api_tokens(int(identity.user["id"]))]
    return AuthApiTokenListResponse(total=len(items),items=items)

@router.post(
    "/api-tokens",
    response_model=AuthApiTokenCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Utwórz własny token API",
    description="Tworzy długowieczny Bearer token bieżącego użytkownika. Pełny sekret jest zwracany tylko przy utworzeniu.",
    response_description="Nowy token API i jego metadane.",
    operation_id="auth.api_tokens.create",
)
def create_api_token(body: AuthApiTokenCreateRequest, identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthApiTokenCreateResponse:
    result=api.auth_api_token_create(int(identity.user["id"]),name=body.name)
    return AuthApiTokenCreateResponse(status="created",token=result["token"],item=AuthApiTokenResponse(**result["item"]))

@router.delete(
    "/api-tokens/{token_id}",
    response_model=AuthApiTokenMutationResponse,
    summary="Unieważnij własny token API",
    description="Unieważnia wskazany token API należący do bieżącego użytkownika.",
    response_description="Metadane unieważnionego tokenu API.",
    operation_id="auth.api_tokens.revoke",
)
def revoke_api_token(token_id: int, identity: Annotated[CurrentIdentity, Depends(get_current_identity)], api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthApiTokenMutationResponse:
    item=api.auth_api_token_revoke(int(identity.user["id"]),token_id)
    return AuthApiTokenMutationResponse(status="revoked",item=AuthApiTokenResponse(**item))

