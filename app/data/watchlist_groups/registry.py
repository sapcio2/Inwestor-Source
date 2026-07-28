"""Rejestr gotowych grup Watchlisty."""

from app.data.watchlist_groups.dividend import DIVIDEND
from app.data.watchlist_groups.models import GroupDefinition
from app.data.watchlist_groups.nasdaq100 import NASDAQ100
from app.data.watchlist_groups.sp500 import SP500
from app.data.watchlist_groups.mwig40 import MWIG40
from app.data.watchlist_groups.swig80 import SWIG80
from app.data.watchlist_groups.technology import TECHNOLOGY
from app.data.watchlist_groups.wig20 import WIG20


_GROUPS = {
    DIVIDEND.name.upper(): DIVIDEND,
    WIG20.name.upper(): WIG20,
    MWIG40.name.upper(): MWIG40,
    NASDAQ100.name.upper(): NASDAQ100,
    SP500.name.upper(): SP500,
    SWIG80.name.upper(): SWIG80,
    TECHNOLOGY.name.upper(): TECHNOLOGY,
}


def get_group(name: str) -> GroupDefinition:
    """Zwraca definicję grupy albo zgłasza czytelny błąd."""

    normalized_name = str(name).strip().upper()

    try:
        return _GROUPS[normalized_name]
    except KeyError as exc:
        available = ", ".join(get_group_names())
        raise ValueError(
            f"Nieznana grupa Watchlisty: {name!r}. "
            f"Dostępne grupy: {available}."
        ) from exc


def get_group_names() -> tuple[str, ...]:
    """Zwraca nazwy dostępnych grup w kolejności alfabetycznej."""

    return tuple(
        sorted(
            (definition.name for definition in _GROUPS.values()),
            key=str.casefold,
        )
    )
