#!/usr/bin/env python3
"""
Inwestor 4.0 RC1.10 — krok 1
Dodanie modelu rankingu całego portfela.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TARGET_FILE = PROJECT_ROOT / "app/intelligence/portfolio_intelligence.py"
BACKUP_DIR = PROJECT_ROOT / "tools/backups"

sys.path.insert(0, str(PROJECT_ROOT))


RANKING_MODEL = '''

@dataclass(slots=True)
class PortfolioRanking:
    """Podsumowanie analizy całego portfela."""

    insights: list[PortfolioInsight]
    best_stock: PortfolioInsight | None
    best_buy: PortfolioInsight | None
    highest_risk: PortfolioInsight | None
    weakest_stock: PortfolioInsight | None
    priority: str
'''


RANKING_METHODS = '''
    def rank_portfolio(
        self,
        positions: list[PortfolioPosition],
        *,
        trends: dict[str, str] | None = None,
        upcoming_events: set[str] | None = None,
    ) -> PortfolioRanking:
        """
        Analizuje pozycje i buduje podsumowanie całego portfela.
        """

        insights = self.analyze_portfolio(
            positions,
            trends=trends,
            upcoming_events=upcoming_events,
        )

        return self.build_ranking(insights)

    def build_ranking(
        self,
        insights: list[PortfolioInsight],
    ) -> PortfolioRanking:
        """
        Wybiera najważniejsze pozycje z gotowych analiz.
        """

        if not insights:
            return PortfolioRanking(
                insights=[],
                best_stock=None,
                best_buy=None,
                highest_risk=None,
                weakest_stock=None,
                priority="Brak pozycji do analizy.",
            )

        ordered = sorted(
            insights,
            key=lambda insight: insight.score,
            reverse=True,
        )

        best_stock = ordered[0]

        best_buy = max(
            ordered,
            key=lambda insight: (
                insight.buy_strength,
                insight.score,
                insight.confidence,
            ),
        )

        risk_priority = {
            "LOW": 1,
            "MEDIUM": 2,
            "HIGH": 3,
        }

        highest_risk = max(
            ordered,
            key=lambda insight: (
                risk_priority.get(insight.risk, 0),
                insight.sell_strength,
                -insight.score,
            ),
        )

        weakest_stock = min(
            ordered,
            key=lambda insight: (
                insight.score,
                -insight.sell_strength,
            ),
        )

        priority = self._build_portfolio_priority(
            best_buy=best_buy,
            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
        )

        return PortfolioRanking(
            insights=ordered,
            best_stock=best_stock,
            best_buy=best_buy,
            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
            priority=priority,
        )

    @staticmethod
    def _build_portfolio_priority(
        *,
        best_buy: PortfolioInsight,
        highest_risk: PortfolioInsight,
        weakest_stock: PortfolioInsight,
    ) -> str:
        """Buduje jedno główne zalecenie dla całego portfela."""

        if highest_risk.risk == "HIGH":
            return (
                f"Najpierw ogranicz ryzyko pozycji "
                f"{highest_risk.ticker}."
            )

        if weakest_stock.score < 40:
            return (
                f"Przeanalizuj możliwość redukcji pozycji "
                f"{weakest_stock.ticker}."
            )

        if best_buy.buy_strength >= 70:
            return (
                f"Najlepszym kandydatem do obserwacji pod zakup "
                f"jest {best_buy.ticker}."
            )

        return (
            "Nie ma obecnie silnego sygnału działania. "
            "Obserwuj portfel i zachowaj dyscyplinę."
        )

'''


def create_backup() -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = (
        BACKUP_DIR
        / f"portfolio_intelligence.py.rc110_step1_{timestamp}.bak"
    )

    shutil.copy2(TARGET_FILE, backup_file)
    return backup_file


def patch_file() -> bool:
    source = TARGET_FILE.read_text(encoding="utf-8")

    model_marker = "class PortfolioRanking:"
    method_marker = "    def rank_portfolio("

    changed = False

    if model_marker not in source:
        insertion_point = "\n\nclass PortfolioIntelligence:"
        if insertion_point not in source:
            raise RuntimeError(
                "Nie znaleziono miejsca dla modelu PortfolioRanking."
            )

        source = source.replace(
            insertion_point,
            RANKING_MODEL + insertion_point,
            1,
        )
        changed = True

    if method_marker not in source:
        insertion_point = "    def analyze_position("
        if insertion_point not in source:
            raise RuntimeError(
                "Nie znaleziono metody analyze_position()."
            )

        source = source.replace(
            insertion_point,
            RANKING_METHODS + insertion_point,
            1,
        )
        changed = True

    if changed:
        TARGET_FILE.write_text(source, encoding="utf-8")

    return changed


def run_tests() -> None:
    py_compile.compile(
        str(TARGET_FILE),
        doraise=True,
    )

    from app.core.services.portfolio_service import portfolio_service
    from app.intelligence.portfolio_intelligence import (
        PortfolioIntelligence,
    )

    positions = portfolio_service.get_positions()

    intelligence = PortfolioIntelligence()
    ranking = intelligence.rank_portfolio(positions)

    print()
    print("TEST RANKINGU PORTFELA")
    print("=" * 50)
    print(f"Liczba pozycji: {len(ranking.insights)}")

    if ranking.best_stock:
        print(
            f"Najlepsza pozycja: "
            f"{ranking.best_stock.ticker} "
            f"({ranking.best_stock.score}/100)"
        )

    if ranking.best_buy:
        print(
            f"Najlepszy kandydat do zakupu: "
            f"{ranking.best_buy.ticker} "
            f"(siła zakupu {ranking.best_buy.buy_strength}/100)"
        )

    if ranking.highest_risk:
        print(
            f"Największe ryzyko: "
            f"{ranking.highest_risk.ticker} "
            f"({ranking.highest_risk.risk})"
        )

    if ranking.weakest_stock:
        print(
            f"Najsłabsza pozycja: "
            f"{ranking.weakest_stock.ticker} "
            f"({ranking.weakest_stock.score}/100)"
        )

    print(f"Priorytet: {ranking.priority}")
    print("=" * 50)


def main() -> int:
    print("RC1.10 krok 1 — model rankingu portfela")
    print(f"Plik: {TARGET_FILE}")

    if not TARGET_FILE.exists():
        print("BŁĄD: Nie znaleziono pliku docelowego.")
        return 1

    backup_file = create_backup()
    print(f"Kopia bezpieczeństwa: {backup_file}")

    try:
        changed = patch_file()

        if changed:
            print("Zmiany zostały zapisane.")
        else:
            print("Aktualizacja była już wcześniej zastosowana.")

        run_tests()

    except Exception as error:
        print()
        print(f"BŁĄD: {error}")
        print("Przywracam plik z kopii bezpieczeństwa.")
        shutil.copy2(backup_file, TARGET_FILE)
        return 1

    print()
    print("RC1.10 krok 1 zakończony pomyślnie.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
