"""
RC1.11 krok 3
Rozbudowanie sekcji „Obserwuj pod zakup” w PortfolioWidget.

Zmiana obejmuje wyłącznie prezentację danych:
- ticker,
- siłę zakupu,
- ocenę techniczną,
- trend,
- sygnał skanera,
- RSI.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "app/dashboard/widgets/portfolio_widget.py"
BACKUP_DIR = ROOT / "tools/backups"


def replace_once(
    text: str,
    old: str,
    new: str,
    description: str,
) -> str:
    """Zastępuje dokładnie jeden oczekiwany fragment."""

    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{description}: oczekiwano 1 wystąpienia, "
            f"znaleziono {count}."
        )

    return text.replace(old, new, 1)


def backup_file() -> None:
    """Tworzy kopię bezpieczeństwa widgetu."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    backup = (
        BACKUP_DIR
        / "portfolio_widget_before_rc111_step3.py"
    )

    shutil.copy2(TARGET, backup)

    print(f"Backup: {backup.relative_to(ROOT)}")


def update_widget() -> None:
    """Rozbudowuje kartę kandydata do zakupu."""

    text = TARGET.read_text(encoding="utf-8")

    old_label = '''        self.best_buy_var = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
        )
'''

    new_label = '''        self.best_buy_var = ttk.Label(
            self,
            font=("Segoe UI", 10),
            anchor="w",
            justify="left",
        )
'''

    text = replace_once(
        text,
        old_label,
        new_label,
        "Konfiguracja best_buy_var",
    )

    old_wrap = '''        self.priority_var.configure(
            wraplength=max(event.width - 48, 200),
        )
'''

    new_wrap = '''        wraplength = max(event.width - 48, 200)

        self.priority_var.configure(
            wraplength=wraplength,
        )

        self.best_buy_var.configure(
            wraplength=wraplength,
        )
'''

    text = replace_once(
        text,
        old_wrap,
        new_wrap,
        "Rozszerzenie obsługi wraplength",
    )

    old_best_buy = '''        if best_buy is not None:
            self.best_buy_var.config(
                text=(
                    f"🛒 Obserwuj pod zakup: "
                    f"{best_buy.ticker} • "
                    f"{best_buy.buy_strength}/100"
                    f"{self._signal_suffix(best_buy)}"
                ),
            )
'''

    new_best_buy = '''        if best_buy is not None:
            self.best_buy_var.config(
                text=self._build_buy_candidate_text(
                    best_buy
                ),
                foreground=self._buy_candidate_color(
                    best_buy.buy_strength
                ),
            )
'''

    text = replace_once(
        text,
        old_best_buy,
        new_best_buy,
        "Rozbudowanie sekcji Obserwuj pod zakup",
    )

    marker = '''    @staticmethod
    def _signal_suffix(insight) -> str:
        """Dodaje sygnał skanera do kandydata zakupowego."""

        signal = str(insight.scan_signal).strip()

        if not signal:
            return ""

        return f" • {signal}"

'''

    helper_methods = '''    @staticmethod
    def _signal_suffix(insight) -> str:
        """Dodaje sygnał skanera do kandydata zakupowego."""

        signal = str(insight.scan_signal).strip()

        if not signal:
            return ""

        return f" • {signal}"

    @staticmethod
    def _trend_description(trend: str) -> tuple[str, str]:
        """Zwraca symbol i polski opis trendu."""

        normalized = str(trend).strip().upper()

        descriptions = {
            "UP": ("⬆", "WZROSTOWY"),
            "DOWN": ("⬇", "SPADKOWY"),
            "NEUTRAL": ("➡", "NEUTRALNY"),
        }

        return descriptions.get(
            normalized,
            ("➡", "NIEOKREŚLONY"),
        )

    @classmethod
    def _build_buy_candidate_text(cls, insight) -> str:
        """Buduje wieloliniowy opis kandydata do zakupu."""

        trend_icon, trend_text = cls._trend_description(
            insight.trend
        )

        lines = [
            "🛒 OBSERWUJ POD ZAKUP",
            "",
            str(insight.ticker),
            (
                f"💪 Siła zakupu: "
                f"{insight.buy_strength}/100"
            ),
        ]

        if insight.technical_score is not None:
            lines.append(
                f"📈 Ocena techniczna: "
                f"{insight.technical_score}/100"
            )
        else:
            lines.append(
                "📈 Ocena techniczna: brak skanu"
            )

        lines.append(
            f"{trend_icon} Trend: {trend_text}"
        )

        signal = str(insight.scan_signal).strip()

        if signal:
            lines.append(
                f"🎯 Sygnał: {signal}"
            )
        else:
            lines.append(
                "🎯 Sygnał: brak"
            )

        if insight.rsi is not None:
            lines.append(
                f"📊 RSI: {insight.rsi:.1f}"
            )

        return "\\n".join(lines)

    @staticmethod
    def _buy_candidate_color(
        buy_strength: int,
    ) -> str:
        """Dobiera kolor sekcji według siły zakupu."""

        if buy_strength >= 75:
            return "#0A6E35"

        if buy_strength >= 55:
            return "#A65A00"

        return "#555555"

'''

    text = replace_once(
        text,
        marker,
        helper_methods,
        "Dodanie generatora opisu kandydata",
    )

    TARGET.write_text(text, encoding="utf-8")

    print(f"Zaktualizowano: {TARGET.relative_to(ROOT)}")


def compile_widget() -> None:
    """Sprawdza składnię widgetu."""

    py_compile.compile(
        str(TARGET),
        doraise=True,
    )

    print(f"Kompilacja OK: {TARGET.relative_to(ROOT)}")


def integration_test() -> None:
    """Sprawdza budowanie tekstu na prawdziwych danych."""

    from app.core.services.portfolio_service import (
        portfolio_service,
    )
    from app.dashboard.widgets.portfolio_widget import (
        PortfolioWidget,
    )
    from app.intelligence.portfolio_intelligence import (
        portfolio_intelligence,
    )

    positions = portfolio_service.get_positions()

    if not positions:
        print(
            "Test prezentacji: OK — brak otwartych pozycji."
        )
        return

    ranking = portfolio_intelligence.rank_portfolio(
        positions
    )

    if ranking.best_buy is None:
        print(
            "Test prezentacji: OK — brak kandydata."
        )
        return

    text = PortfolioWidget._build_buy_candidate_text(
        ranking.best_buy
    )

    print("Test prezentacji: OK")
    print("--------------------------------")
    print(text)
    print("--------------------------------")


def main() -> None:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    backup_file()
    update_widget()
    compile_widget()
    integration_test()

    print()
    print("RC1.11.3 zakończony pomyślnie.")


if __name__ == "__main__":
    main()
