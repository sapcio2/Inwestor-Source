from __future__ import annotations

from collections.abc import Generator
from typing import Any, Protocol

from fastapi import Request

from app.api.internal import InwestorAPI


class BackendAPI(Protocol):
    def health(self) -> dict[str, Any]:
        ...

    def portfolio_summary(
        self,
    ) -> dict[str, Any]:
        ...

    def close(self) -> None:
        ...


def get_backend_api(
    request: Request,
) -> Generator[BackendAPI, None, None]:
    factory = request.app.state.api_factory
    api = factory()

    try:
        yield api
    finally:
        api.close()


def default_api_factory() -> InwestorAPI:
    return InwestorAPI()
