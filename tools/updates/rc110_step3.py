#!/usr/bin/env python3
"""
Inwestor 4.0 RC1.10 — krok 3

Dopracowanie wyglądu rankingu oraz dodanie
wskaźnika jakości całego portfela.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = PROJECT_ROOT / "tools/backups"

INTELLIGENCE_FILE = (
    PROJECT_ROOT
    / "app/intelligence/portfolio_intelligence.py"
)

WIDGET_FILE = (
    PROJECT_ROOT
    / "app/dashboard/widgets/portfolio_widget.py"
)

sys.path.insert(0, str(PROJECT_ROOT))


def create_backup(path: Path) -> Path:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = (
        BACKUP_DIR
        / f"{path.name}.rc110_step3_{timestamp}.bak"
    )

    shutil.copy2(path, backup_file)
    return backup_file


def replace_once(
    source: str,
    old: str,
    new: str,
    description: str,
) -> tuple[str, bool]:
    if new in source:
        return source, False

    if old not in source:
        raise RuntimeError(
            f"Nie znaleziono fragmentu: {description}"
        )

    return source.replace(old, new, 1), True


def patch_intelligence() -> bool:
    source = INTELLIGENCE_FILE.read_text(encoding="utf-8")
    changed = False

    source, applied = replace_once(
        source,
        '''    weakest_stock: PortfolioInsight | None
    priority: str
''',
        '''    weakest_stock: PortfolioInsight | None
    portfolio_score: int
    priority: str
''',
        "pole portfolio_score w PortfolioRanking",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''                highest_risk=None,
                weakest_stock=None,
                priority="Brak pozycji do analizy.",
''',
        '''                highest_risk=None,
                weakest_stock=None,
                portfolio_score=0,
                priority="Brak pozycji do analizy.",
''',
        "pusty ranking",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''        weakest_stock = min(
            ordered,
            key=lambda insight: (
                insight.score,
                -insight.sell_strength,
            ),
        )

        priority = self._build_portfolio_priority(
''',
        '''        weakest_stock = min(
            ordered,
            key=lambda insight: (
                insight.score,
                -insight.sell_strength,
            ),
        )

        portfolio_score = round(
            sum(insight.score for insight in ordered)
            / len(ordered)
        )

        priority = self._build_portfolio_priority(
''',
        "obliczanie jakości portfela",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
            priority=priority,
''',
        '''            highest_risk=highest_risk,
            weakest_stock=weakest_stock,
            portfolio_score=portfolio_score,
            priority=priority,
''',
        "przekazanie jakości do PortfolioRanking",
    )
    changed |= applied

    if changed:
        INTELLIGENCE_FILE.write_text(
            source,
            encoding="utf-8",
        )

    return changed


def patch_widget() -> bool:
    source = WIDGET_FILE.read_text(encoding="utf-8")
    changed = False

    source, applied = replace_once(
        source,
        '''        self.best_stock_var = ttk.Label(
            self,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
''',
        '''        self.quality_var = ttk.Label(
            self,
            font=("Segoe UI", 14, "bold"),
            anchor="w",
        )

        self.best_stock_var = ttk.Label(
            self,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
''',
        "etykieta jakości portfela",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''        self.best_stock_var.grid(
            row=9,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=10,
''',
        '''        self.quality_var.grid(
            row=9,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.best_stock_var.grid(
            row=10,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=11,
''',
        "położenie wskaźnika jakości",
    )
    changed |= applied

    source = source.replace(
        '''        self.highest_risk_var.grid(
            row=11,
''',
        '''        self.highest_risk_var.grid(
            row=12,
''',
        1,
    )

    source = source.replace(
        '''        self.weakest_stock_var.grid(
            row=12,
''',
        '''        self.weakest_stock_var.grid(
            row=13,
''',
        1,
    )

    source = source.replace(
        '''        self.priority_var.grid(
            row=13,
''',
        '''        self.priority_var.grid(
            row=14,
''',
        1,
    )

    source, applied = replace_once(
        source,
        '''        best_stock = ranking.best_stock
        best_buy = ranking.best_buy
        highest_risk = ranking.highest_risk
        weakest_stock = ranking.weakest_stock

        if best_stock is not None:
''',
        '''        best_stock = ranking.best_stock
        best_buy = ranking.best_buy
        highest_risk = ranking.highest_risk
        weakest_stock = ranking.weakest_stock

        quality_color = self._quality_color(
            ranking.portfolio_score
        )

        self.quality_var.config(
            text=(
                f"Jakość portfela: "
                f"{ranking.portfolio_score}/100"
            ),
            foreground=quality_color,
        )

        if best_stock is not None:
''',
        "wyświetlanie jakości portfela",
    )
    changed |= applied

    replacements = [
        (
            '''                    f"🏆 Najlepsza pozycja: "
                    f"{best_stock.ticker} "
                    f"({best_stock.score}/100)"
''',
            '''                    f"🏆 Najlepsza: "
                    f"{best_stock.ticker} • "
                    f"{best_stock.score}/100"
''',
        ),
        (
            '''                    f"🛒 Kandydat do zakupu: "
                    f"{best_buy.ticker} "
                    f"({best_buy.buy_strength}/100)"
''',
            '''                    f"🛒 Obserwuj pod zakup: "
                    f"{best_buy.ticker} • "
                    f"{best_buy.buy_strength}/100"
''',
        ),
        (
            '''                    f"⚠ Największe ryzyko: "
                    f"{highest_risk.ticker} "
                    f"({highest_risk.risk})"
''',
            '''                    f"⚠ Ryzyko: "
                    f"{highest_risk.ticker} • "
                    f"{highest_risk.risk}"
''',
        ),
        (
            '''                    f"📉 Najsłabsza pozycja: "
                    f"{weakest_stock.ticker} "
                    f"({weakest_stock.score}/100)"
''',
            '''                    f"📉 Najsłabsza: "
                    f"{weakest_stock.ticker} • "
                    f"{weakest_stock.score}/100"
''',
        ),
        (
            '''            text=f"🎯 Priorytet: {ranking.priority}",
''',
            '''            text=(
                f"🎯 Dzisiaj: "
                f"{self._shorten_priority(ranking.priority)}"
            ),
''',
        ),
    ]

    for old, new in replacements:
        if old in source:
            source = source.replace(old, new, 1)
            changed = True
        elif new not in source:
            raise RuntimeError(
                "Nie znaleziono tekstu rankingu do skrócenia."
            )

    source, applied = replace_once(
        source,
        '''    def _show_empty_ranking(self):
        """Wyświetla informację o braku pozycji."""
''',
        '''    @staticmethod
    def _quality_color(score: int) -> str:
        """Zwraca kolor wskaźnika jakości portfela."""

        if score < 40:
            return "#C62828"

        if score < 60:
            return "#A65A00"

        return "#0A8F3D"

    @staticmethod
    def _shorten_priority(priority: str) -> str:
        """Skraca priorytet do formy kokpitowej."""

        prefix = "Przeanalizuj możliwość redukcji pozycji "
        if priority.startswith(prefix):
            ticker = priority.removeprefix(prefix).rstrip(".")
            return f"Rozważ redukcję {ticker}"

        prefix = "Najpierw ogranicz ryzyko pozycji "
        if priority.startswith(prefix):
            ticker = priority.removeprefix(prefix).rstrip(".")
            return f"Ogranicz ryzyko {ticker}"

        return priority

    def _show_empty_ranking(self):
        """Wyświetla informację o braku pozycji."""
''',
        "metody formatowania rankingu",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''        self.best_stock_var.config(
            text="Brak pozycji do analizy.",
''',
        '''        self.quality_var.config(
            text="Jakość portfela: brak danych",
            foreground="#555555",
        )
        self.best_stock_var.config(
            text="Brak pozycji do analizy.",
''',
        "obsługa pustego rankingu",
    )
    changed |= applied

    source, applied = replace_once(
        source,
        '''        self.best_stock_var.config(
            text="Nie udało się pobrać rankingu portfela.",
''',
        '''        self.quality_var.config(
            text="Jakość portfela: błąd danych",
            foreground="#C62828",
        )
        self.best_stock_var.config(
            text="Nie udało się pobrać rankingu portfela.",
''',
        "obsługa błędu rankingu",
    )
    changed |= applied

    if changed:
        WIDGET_FILE.write_text(
            source,
            encoding="utf-8",
        )

    return changed


def run_tests() -> None:
    py_compile.compile(
        str(INTELLIGENCE_FILE),
        doraise=True,
    )
    py_compile.compile(
        str(WIDGET_FILE),
        doraise=True,
    )

    from app.core.services.portfolio_service import portfolio_service
    from app.intelligence.portfolio_intelligence import (
        portfolio_intelligence,
    )

    positions = portfolio_service.get_positions()
    ranking = portfolio_intelligence.rank_portfolio(positions)

    print()
    print("TEST RC1.10 KROK 3")
    print("=" * 52)
    print(f"Liczba pozycji: {len(ranking.insights)}")
    print(f"Jakość portfela: {ranking.portfolio_score}/100")

    if ranking.best_stock:
        print(
            f"Najlepsza: "
            f"{ranking.best_stock.ticker} • "
            f"{ranking.best_stock.score}/100"
        )

    if ranking.best_buy:
        print(
            f"Obserwuj pod zakup: "
            f"{ranking.best_buy.ticker} • "
            f"{ranking.best_buy.buy_strength}/100"
        )

    if ranking.highest_risk:
        print(
            f"Ryzyko: "
            f"{ranking.highest_risk.ticker} • "
            f"{ranking.highest_risk.risk}"
        )

    if ranking.weakest_stock:
        print(
            f"Najsłabsza: "
            f"{ranking.weakest_stock.ticker} • "
            f"{ranking.weakest_stock.score}/100"
        )

    print(f"Priorytet: {ranking.priority}")
    print("=" * 52)


def main() -> int:
    print("RC1.10 krok 3 — jakość i wygląd rankingu")

    for path in (INTELLIGENCE_FILE, WIDGET_FILE):
        if not path.exists():
            print(f"BŁĄD: Nie znaleziono pliku: {path}")
            return 1

    intelligence_backup = create_backup(INTELLIGENCE_FILE)
    widget_backup = create_backup(WIDGET_FILE)

    print(f"Kopia logiki: {intelligence_backup}")
    print(f"Kopia widgetu: {widget_backup}")

    try:
        intelligence_changed = patch_intelligence()
        widget_changed = patch_widget()

        if intelligence_changed:
            print("Dodano wskaźnik jakości portfela.")

        if widget_changed:
            print("Dopracowano wygląd PortfolioWidget.")

        if not intelligence_changed and not widget_changed:
            print("Aktualizacja była już zastosowana.")

        run_tests()

    except Exception as error:
        print()
        print(f"BŁĄD: {error}")
        print("Przywracam oba pliki z kopii bezpieczeństwa.")

        shutil.copy2(
            intelligence_backup,
            INTELLIGENCE_FILE,
        )
        shutil.copy2(
            widget_backup,
            WIDGET_FILE,
        )
        return 1

    print()
    print("RC1.10 krok 3 zakończony pomyślnie.")
    print("Uruchom aplikację i sprawdź panel PORTFEL.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
