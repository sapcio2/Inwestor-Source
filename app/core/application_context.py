"""
Application Context
Inwestor 5.0 RC1

Centralne miejsce przechowywania obiektów aplikacji.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ApplicationContext:
    """
    Główny kontekst aplikacji.

    Docelowo będzie przechowywał:
      - połączenie z bazą
      - konfigurację
      - aktywny profil
      - silniki analityczne
      - cache
    """

    database: Optional[object] = None
    settings: Optional[object] = None

    portfolio_engine: Optional[object] = None
    valuation_engine: Optional[object] = None
    risk_engine: Optional[object] = None
    ranking_engine: Optional[object] = None
    capital_engine: Optional[object] = None
    events_engine: Optional[object] = None

    version: str = "5.0 RC1"


# Jedna globalna instancja dla całej aplikacji.
app_context = ApplicationContext()
