from __future__ import annotations

from copy import deepcopy
from typing import Any


def restore_nonempty_user_context(
    scoped: dict[str, Any],
    snapshot: dict[str, Any],
    *,
    owned: set[str],
    financial_health: dict[str, Any] | None,
) -> dict[str, Any]:
    if not owned:
        return scoped

    if "portfolio_health" in snapshot:
        scoped["portfolio_health"] = deepcopy(snapshot.get("portfolio_health"))

    # Events remain user-scoped here. The legacy administrator receives the
    # full portfolio + watchlist calendar one layer higher in InternalAPI.
    return scoped
