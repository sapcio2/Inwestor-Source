from __future__ import annotations

from threading import Lock

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from app.core.services.identity import IdentityError, IdentityService, UserRole
from app.database.db import connect, init_schema


router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
_BOOTSTRAP_LOCK = Lock()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FirstAdminStatusResponse(StrictModel):
    required: bool


class FirstAdminCreateRequest(StrictModel):
    username: str = Field(min_length=3, max_length=64)
    display_name: str = Field(default="", max_length=120)
    password: str = Field(min_length=12, max_length=256)


class FirstAdminCreateResponse(StrictModel):
    status: str
    username: str


def _user_count(connection) -> int:
    row = connection.execute("SELECT COUNT(*) FROM auth_users").fetchone()
    return int(row[0] if row is not None else 0)


@router.get(
    "/bootstrap-status",
    response_model=FirstAdminStatusResponse,
    summary="Sprawdź potrzebę utworzenia pierwszego administratora",
    description=(
        "Publiczny endpoint pierwszego uruchomienia. Informuje wyłącznie, "
        "czy baza nie zawiera jeszcze żadnego użytkownika."
    ),
    response_description="Stan bootstrapu pierwszego administratora.",
    operation_id="auth.bootstrap.status",
)
def bootstrap_status() -> FirstAdminStatusResponse:
    connection = connect()
    try:
        init_schema(connection)
        return FirstAdminStatusResponse(required=_user_count(connection) == 0)
    finally:
        connection.close()


@router.post(
    "/bootstrap-admin",
    response_model=FirstAdminCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Utwórz pierwszego administratora",
    description=(
        "Tworzy pierwsze konto ADMIN wyłącznie wtedy, gdy baza nie zawiera jeszcze "
        "żadnego użytkownika. Po pierwszym utworzeniu endpoint zwraca konflikt."
    ),
    response_description="Potwierdzenie utworzenia pierwszego administratora.",
    operation_id="auth.bootstrap.create_admin",
)
def bootstrap_admin(body: FirstAdminCreateRequest) -> FirstAdminCreateResponse:
    with _BOOTSTRAP_LOCK:
        connection = connect()
        try:
            init_schema(connection)
            if _user_count(connection) != 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Pierwszy administrator został już utworzony.",
                )

            username = body.username.strip()
            display_name = body.display_name.strip()

            try:
                IdentityService(connection).create_user(
                    username=username,
                    password=body.password,
                    display_name=display_name,
                    role=UserRole.ADMIN,
                    enabled=True,
                    must_change_password=False,
                )
            except IdentityError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=str(exc),
                ) from exc

            return FirstAdminCreateResponse(status="created", username=username)
        finally:
            connection.close()
