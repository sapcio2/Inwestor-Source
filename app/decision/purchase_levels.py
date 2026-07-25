from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PurchaseLevels:
    buy1: float
    buy2: float
    buy3: float


def calculate_purchase_levels(
    fair_value: float,
    *,
    strategy: str = "standard",
    margin_of_safety: float = 0.20,
) -> PurchaseLevels:
    """
    Wylicza poziomy zakupów na podstawie wartości godziwej.

    Aktualnie obsługiwana strategia:
      - standard
    """

    if fair_value <= 0:
        raise ValueError("fair_value must be greater than zero")

    if not 0 <= margin_of_safety < 1:
        raise ValueError(
            "margin_of_safety must be in range [0, 1)"
        )

    if strategy != "standard":
        raise ValueError(
            f"Unsupported strategy: {strategy}"
        )

    buy3 = fair_value * (1 - margin_of_safety)

    buy2 = fair_value - (fair_value - buy3) * 0.5

    buy1 = fair_value - (fair_value - buy2) * 0.5

    return PurchaseLevels(
        buy1=round(buy1, 2),
        buy2=round(buy2, 2),
        buy3=round(buy3, 2),
    )
