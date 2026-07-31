"""Wspólna identyfikacja instrumentów dla wielu rynków.

RC1.30.2a
---------

Moduł nie zmienia jeszcze schematu bazy ani zachowania istniejących
serwisów. Dostarcza jeden spójny sposób budowania i porównywania
tożsamości instrumentu jako pary:

    rynek + ticker

Przykłady:

    GPW:BDX
    USA:BDX
    GPW:PEP
    USA:PEP
"""

from __future__ import annotations

from dataclasses import dataclass


INSTRUMENT_KEY_SEPARATOR = ":"


def normalize_ticker(value: object) -> str:
    """Normalizuje ticker do postaci używanej wewnętrznie."""

    return str(value or "").strip().upper()


def normalize_market(value: object) -> str:
    """Normalizuje nazwę rynku do postaci używanej wewnętrznie."""

    return str(value or "").strip().upper()


@dataclass(frozen=True, slots=True, order=True)
class InstrumentIdentity:
    """Jednoznaczna tożsamość instrumentu na konkretnym rynku."""

    market: str
    ticker: str

    def __post_init__(self) -> None:
        normalized_market = normalize_market(self.market)
        normalized_ticker = normalize_ticker(self.ticker)

        if not normalized_market:
            raise ValueError("Rynek instrumentu nie może być pusty.")

        if not normalized_ticker:
            raise ValueError("Ticker instrumentu nie może być pusty.")

        if INSTRUMENT_KEY_SEPARATOR in normalized_market:
            raise ValueError(
                "Rynek nie może zawierać separatora "
                f"{INSTRUMENT_KEY_SEPARATOR!r}."
            )

        if INSTRUMENT_KEY_SEPARATOR in normalized_ticker:
            raise ValueError(
                "Ticker nie może zawierać separatora "
                f"{INSTRUMENT_KEY_SEPARATOR!r}."
            )

        object.__setattr__(self, "market", normalized_market)
        object.__setattr__(self, "ticker", normalized_ticker)

    @property
    def key(self) -> str:
        """Zwraca stabilny klucz tekstowy, np. ``GPW:BDX``."""

        return (
            f"{self.market}"
            f"{INSTRUMENT_KEY_SEPARATOR}"
            f"{self.ticker}"
        )

    def __str__(self) -> str:
        return self.key


def instrument_identity(
    ticker: object,
    market: object,
) -> InstrumentIdentity:
    """Buduje znormalizowaną tożsamość instrumentu."""

    return InstrumentIdentity(
        market=normalize_market(market),
        ticker=normalize_ticker(ticker),
    )


def instrument_key(
    ticker: object,
    market: object,
) -> str:
    """Buduje tekstowy klucz instrumentu, np. ``USA:BDX``."""

    return instrument_identity(
        ticker=ticker,
        market=market,
    ).key


def parse_instrument_key(value: object) -> InstrumentIdentity:
    """Parsuje klucz ``RYNEK:TICKER`` do modelu tożsamości."""

    text = str(value or "").strip()

    if text.count(INSTRUMENT_KEY_SEPARATOR) != 1:
        raise ValueError(
            "Klucz instrumentu musi mieć format RYNEK:TICKER."
        )

    market, ticker = text.split(
        INSTRUMENT_KEY_SEPARATOR,
        maxsplit=1,
    )

    return InstrumentIdentity(
        market=market,
        ticker=ticker,
    )


def same_instrument(
    *,
    first_ticker: object,
    first_market: object,
    second_ticker: object,
    second_market: object,
) -> bool:
    """Sprawdza, czy oba wskazania opisują ten sam instrument."""

    try:
        first = instrument_identity(
            ticker=first_ticker,
            market=first_market,
        )
        second = instrument_identity(
            ticker=second_ticker,
            market=second_market,
        )
    except ValueError:
        return False

    return first == second


def same_ticker(
    first_ticker: object,
    second_ticker: object,
) -> bool:
    """Porównuje same tickery bez uwzględniania rynku."""

    first = normalize_ticker(first_ticker)
    second = normalize_ticker(second_ticker)

    return bool(first and second and first == second)


def same_market(
    first_market: object,
    second_market: object,
) -> bool:
    """Porównuje rynki po normalizacji."""

    first = normalize_market(first_market)
    second = normalize_market(second_market)

    return bool(first and second and first == second)


def is_market_collision(
    *,
    existing_ticker: object,
    existing_market: object,
    candidate_ticker: object,
    candidate_market: object,
) -> bool:
    """Rozpoznaje identyczny ticker należący do innego rynku."""

    return (
        same_ticker(existing_ticker, candidate_ticker)
        and not same_market(existing_market, candidate_market)
        and bool(normalize_market(existing_market))
        and bool(normalize_market(candidate_market))
    )
