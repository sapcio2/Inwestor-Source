"""
Formatters
==========

Wspólne funkcje formatowania danych
wykorzystywane przez widgety dashboardu.
"""

from datetime import datetime


def format_pln(value: float, decimals: int = 0) -> str:
    """Formatuje kwotę w polskim zapisie."""

    formatted = f"{value:,.{decimals}f}"
    formatted = formatted.replace(",", " ").replace(".", ",")

    return f"{formatted} PLN"


def format_date_short(value: str) -> str:
    """Zamienia datę YYYY-MM-DD na DD.MM."""

    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d.%m")
    except ValueError:
        return value
