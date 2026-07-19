#!/usr/bin/env python3
"""
Inwestor 4.0 RC1
RC1.9 — Krok 3

Łączy PortfolioService z PortfolioIntelligence.
"""

from pathlib import Path
import py_compile
import shutil
import sys


PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
TARGET = PROJECT_ROOT / "app/intelligence/portfolio_intelligence.py"
BACKUP = TARGET.with_suffix(".py.bak_rc19_step3")


def fail(message: str) -> None:
    print(f"[BŁĄD] {message}")
    sys.exit(1)


print("=" * 52)
print("Inwestor 4.0 RC1 — aktualizacja RC1.9, krok 3")
print("=" * 52)

if not TARGET.exists():
    fail(f"Nie znaleziono pliku: {TARGET}")

original = TARGET.read_text(encoding="utf-8")
updated = original

import_line = (
    "from app.core.services.portfolio_service "
    "import PortfolioPosition\n"
)

if import_line not in updated:
    marker = "from dataclasses import dataclass, field\n"

    if marker not in updated:
        fail("Nie znaleziono importu dataclass.")

    updated = updated.replace(
        marker,
        marker + "\n" + import_line,
        1,
    )
    print("[OK] przygotowano import PortfolioPosition")
else:
    print("[OK] import PortfolioPosition już istnieje")

methods = '''
    def analyze_position(
        self,
        position: PortfolioPosition,
        *,
        trend: str = "NEUTRAL",
        has_upcoming_event: bool = False,
    ) -> PortfolioInsight:
        """
        Analizuje rzeczywistą pozycję pobraną z PortfolioService.
        """

        return self.analyze(
            ticker=position.ticker,
            position_weight=position.position_weight,
            profit_loss_pct=position.profit_loss_pct,
            trend=trend,
            has_upcoming_event=has_upcoming_event,
        )

    def analyze_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> list[PortfolioInsight]:
        """
        Analizuje wszystkie pozycje i zwraca ranking według oceny.

        Najwyżej ocenione pozycje znajdują się na początku listy.
        """

        trends = trends or {}
        upcoming_events = upcoming_events or set()

        insights = [
            self.analyze_position(
                position,
                trend=trends.get(
                    position.ticker.upper(),
                    "NEUTRAL",
                ),
                has_upcoming_event=(
                    position.ticker.upper() in upcoming_events
                ),
            )
            for position in positions
        ]

        return sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )

'''

if "def analyze_position(" not in updated:
    marker = "    def analyze(\n"

    if marker not in updated:
        fail("Nie znaleziono metody analyze().")

    updated = updated.replace(
        marker,
        methods + marker,
        1,
    )
    print("[OK] dodano analyze_position()")
else:
    print("[OK] analyze_position() już istnieje")

if "def analyze_portfolio(" in original:
    print("[OK] analyze_portfolio() już istnieje")
elif "def analyze_portfolio(" in updated:
    print("[OK] dodano analyze_portfolio()")

if updated == original:
    print("[INFO] Plik nie wymaga zmian.")
else:
    shutil.copy2(TARGET, BACKUP)
    print(f"[OK] wykonano kopię: {BACKUP.name}")

    TARGET.write_text(updated, encoding="utf-8")
    print("[OK] zapisano portfolio_intelligence.py")

try:
    py_compile.compile(str(TARGET), doraise=True)
except Exception as error:
    if BACKUP.exists():
        shutil.copy2(BACKUP, TARGET)

    fail(
        "Błąd składni. Przywrócono poprzednią wersję.\n"
        f"{error}"
    )

print("[OK] sprawdzenie składni zakończone")

try:
    from app.core.services.portfolio_service import portfolio_service
    from app.intelligence.portfolio_intelligence import (
        portfolio_intelligence,
    )

    positions = portfolio_service.get_positions()
    ranking = portfolio_intelligence.analyze_portfolio(positions)

    print(f"[OK] pobrano pozycji: {len(positions)}")
    print(f"[OK] utworzono ocen: {len(ranking)}")

    print()
    print("Pierwsze trzy pozycje rankingu:")

    for insight in ranking[:3]:
        print(
            f"  {insight.ticker:6} "
            f"{insight.score:3}/100  "
            f"{insight.risk:6}  "
            f"{insight.recommendation}"
        )

except Exception as error:
    fail(f"Test integracyjny nie powiódł się:\n{error}")

print()
print("=" * 52)
print("RC1.9 krok 3 zakończony poprawnie.")
print("=" * 52)
