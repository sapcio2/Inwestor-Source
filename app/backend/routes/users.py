from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.backend.authorization import CurrentIdentity, administrator, get_current_identity
from app.backend.dependencies import BackendAPI, get_backend_api
from app.backend.schemas import (
    AdminPasswordResetRequest,
    AuthUserResponse,
    UserCreateRequest,
    UserListResponse,
    UserMutationResponse,
    UserUpdateRequest,
)
from app.core.services.identity import IdentityError, UserConflictError, UserNotFoundError

router = APIRouter(
    prefix="/api/v1/users",
    tags=["Users"],
    dependencies=[Depends(administrator)],
)

def _user(data: dict) -> AuthUserResponse:
    return AuthUserResponse(**data)

def _error(error: Exception) -> None:
    if isinstance(error, UserNotFoundError):
        raise HTTPException(status_code=404, detail=str(error)) from error
    if isinstance(error, UserConflictError):
        raise HTTPException(status_code=409, detail=str(error)) from error
    if isinstance(error, IdentityError):
        raise HTTPException(status_code=422, detail=str(error)) from error
    raise error

@router.get("", response_model=UserListResponse, summary="Pobierz użytkowników",
    description="Zwraca wszystkie konta użytkowników.", response_description="Lista użytkowników.",
    operation_id="users.list")
def list_users(api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserListResponse:
    items = [_user(item) for item in api.auth_users_list()]
    return UserListResponse(total=len(items), items=items)

@router.get("/{user_id}", response_model=AuthUserResponse, summary="Pobierz użytkownika",
    description="Zwraca wskazane konto użytkownika.", response_description="Dane użytkownika.",
    operation_id="users.get")
def get_user(user_id: int, api: Annotated[BackendAPI, Depends(get_backend_api)]) -> AuthUserResponse:
    try:
        return _user(api.auth_user_get(user_id))
    except Exception as error:
        _error(error)
        raise AssertionError

@router.post("", response_model=UserMutationResponse, status_code=status.HTTP_201_CREATED,
    summary="Utwórz użytkownika", description="Tworzy nowe konto użytkownika.",
    response_description="Utworzone konto.", operation_id="users.create")
def create_user(body: UserCreateRequest, api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserMutationResponse:
    try:
        result = api.auth_user_create(
            username=body.username, password=body.password, display_name=body.display_name,
            role=body.role, enabled=body.enabled, must_change_password=body.must_change_password,
        )
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="created", user=_user(result))

@router.patch("/{user_id}", response_model=UserMutationResponse, summary="Zmień użytkownika",
    description="Zmienia nazwę wyświetlaną, rolę albo wymóg zmiany hasła.",
    response_description="Zmienione konto.", operation_id="users.update")
def update_user(user_id: int, body: UserUpdateRequest,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserMutationResponse:
    if user_id == int(identity.user["id"]) and body.role not in (None, "ADMIN"):
        raise HTTPException(status_code=409, detail="Administrator nie może zmienić własnej roli.")
    try:
        result = api.auth_user_update(
            user_id, display_name=body.display_name, role=body.role,
            must_change_password=body.must_change_password,
        )
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="updated", user=_user(result))

@router.post("/{user_id}/enable", response_model=UserMutationResponse, summary="Włącz użytkownika",
    description="Odblokowuje konto użytkownika.", response_description="Włączone konto.",
    operation_id="users.enable")
def enable_user(user_id: int, api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserMutationResponse:
    try:
        result = api.auth_user_set_enabled(user_id, True)
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="enabled", user=_user(result))

@router.post("/{user_id}/disable", response_model=UserMutationResponse, summary="Wyłącz użytkownika",
    description="Blokuje konto i unieważnia wszystkie jego sesje.", response_description="Wyłączone konto.",
    operation_id="users.disable")
def disable_user(user_id: int,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserMutationResponse:
    if user_id == int(identity.user["id"]):
        raise HTTPException(status_code=409, detail="Administrator nie może wyłączyć własnego konta.")
    try:
        result = api.auth_user_set_enabled(user_id, False)
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="disabled", user=_user(result))

@router.delete(
    "/{user_id}",
    response_model=UserMutationResponse,
    summary="Usuń użytkownika",
    description="Usuwa konto użytkownika i jego prywatne dane.",
    response_description="Usunięte konto.",
    operation_id="users.delete",
)
def delete_user(
    user_id: int,
    identity: Annotated[CurrentIdentity, Depends(get_current_identity)],
    api: Annotated[BackendAPI, Depends(get_backend_api)],
) -> UserMutationResponse:
    if user_id == int(identity.user["id"]):
        raise HTTPException(
            status_code=409,
            detail="Administrator nie może usunąć własnego konta.",
        )
    try:
        result = api.auth_user_delete(user_id)
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="deleted", user=_user(result))


@router.post("/{user_id}/reset-password", response_model=UserMutationResponse,
    summary="Zresetuj hasło użytkownika",
    description="Ustawia nowe hasło, wymusza jego zmianę i unieważnia wszystkie sesje.",
    response_description="Konto po resecie hasła.", operation_id="users.reset_password")
def reset_password(user_id: int, body: AdminPasswordResetRequest,
    api: Annotated[BackendAPI, Depends(get_backend_api)]) -> UserMutationResponse:
    try:
        result = api.auth_user_reset_password(user_id, new_password=body.new_password)
    except Exception as error:
        _error(error)
        raise AssertionError
    return UserMutationResponse(status="password_reset", user=_user(result))
