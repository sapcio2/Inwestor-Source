"""Backend webowy Inwestora 5.0.

Moduł nie importuje aplikacji FastAPI podczas inicjalizacji pakietu.
Dzięki temu moduły współdzielone z aplikacją desktopową mogą bezpiecznie
importować np. ``app.backend.xtb_import`` bez cyklicznego importu:
``app.api.internal -> app.backend -> app.backend.application -> app.api.internal``.
"""

from __future__ import annotations

from typing import Any


def create_app(*args: Any, **kwargs: Any) -> Any:
    """Utwórz aplikację FastAPI, ładując fabrykę dopiero przy wywołaniu."""
    from app.backend.application import create_app as _create_app

    return _create_app(*args, **kwargs)


__all__ = ["create_app"]
