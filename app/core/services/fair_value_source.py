"""
Źródła wartości godziwej (Fair Value).
"""

MANUAL = "MANUAL"
VALUATION_ENGINE = "VALUATION_ENGINE"
UNKNOWN = ""


def normalize(value: str | None) -> str:
    if value is None:
        return UNKNOWN

    value = str(value).strip().upper()

    if value in (
        MANUAL,
        VALUATION_ENGINE,
    ):
        return value

    return UNKNOWN
