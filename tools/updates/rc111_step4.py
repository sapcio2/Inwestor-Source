"""
RC1.11 krok 4

Dodanie przewijanego obszaru dla sekcji „RANKING PORTFELA”.

Górna część panelu pozostaje nieruchoma:
- wartość portfela,
- liczba pozycji,
- wynik,
- dostępna gotówka.

Przewijana jest wyłącznie dolna część z rankingiem.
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
    """Zastępuje dokładnie jedno oczekiwane wystąpienie."""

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
        / "portfolio_widget_before_rc111_step4.py"
    )

    shutil.copy2(TARGET, backup)

    print(f"Backup: {backup.relative_to(ROOT)}")


def update_widget() -> None:
    """Przenosi ranking do przewijanego obszaru."""

    text = TARGET.read_text(encoding="utf-8")

    text = replace_once(
        text,
        "from tkinter import ttk\n",
        "import tkinter as tk\nfrom tkinter import ttk\n",
        "Dodanie importu tkinter",
    )

    text = replace_once(
        text,
        """        self.columnconfigure(0, weight=1)

        self.value_var = ttk.Label(
""",
        """        self.columnconfigure(0, weight=1)
        self.rowconfigure(7, weight=1)

        self.value_var = ttk.Label(
""",
        "Konfiguracja wysokości sekcji rankingu",
    )

    old_ranking_start = '''        self.ranking_separator = ttk.Separator(
            self,
            orient="horizontal",
        )
'''

    new_ranking_start = '''        canvas_background = (
            ttk.Style().lookup("TFrame", "background")
            or "#F0F0F0"
        )

        self.ranking_container = ttk.Frame(self)
        self.ranking_container.columnconfigure(0, weight=1)
        self.ranking_container.rowconfigure(0, weight=1)

        self.ranking_canvas = tk.Canvas(
            self.ranking_container,
            highlightthickness=0,
            borderwidth=0,
            background=canvas_background,
        )

        self.ranking_scrollbar = ttk.Scrollbar(
            self.ranking_container,
            orient="vertical",
            command=self.ranking_canvas.yview,
        )

        self.ranking_canvas.configure(
            yscrollcommand=self.ranking_scrollbar.set,
        )

        self.ranking_frame = ttk.Frame(
            self.ranking_canvas,
        )

        self.ranking_frame.columnconfigure(0, weight=1)

        self.ranking_window = self.ranking_canvas.create_window(
            (0, 0),
            window=self.ranking_frame,
            anchor="nw",
        )

        self.ranking_canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.ranking_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
        )

        self.ranking_separator = ttk.Separator(
            self.ranking_frame,
            orient="horizontal",
        )
'''

    text = replace_once(
        text,
        old_ranking_start,
        new_ranking_start,
        "Dodanie kontenera przewijania",
    )

    ranking_widgets = (
        "ranking_title",
        "quality_var",
        "best_stock_var",
        "best_buy_var",
        "highest_risk_var",
        "weakest_stock_var",
        "priority_var",
    )

    for widget_name in ranking_widgets:
        old = f'''        self.{widget_name} = ttk.Label(
            self,
'''
        new = f'''        self.{widget_name} = ttk.Label(
            self.ranking_frame,
'''

        text = replace_once(
            text,
            old,
            new,
            f"Przeniesienie {widget_name} do ranking_frame",
        )

    old_grid_block = '''        self.ranking_separator.grid(
            row=7,
            column=0,
            sticky="ew",
            pady=(16, 12),
        )

        self.ranking_title.grid(
            row=8,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.quality_var.grid(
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
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.highest_risk_var.grid(
            row=12,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.weakest_stock_var.grid(
            row=13,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.priority_var.grid(
            row=14,
            column=0,
            sticky="ew",
        )
'''

    new_grid_block = '''        self.ranking_container.grid(
            row=7,
            column=0,
            sticky="nsew",
            pady=(16, 0),
        )

        self.ranking_separator.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 12),
        )

        self.ranking_title.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.quality_var.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.best_stock_var.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.best_buy_var.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.highest_risk_var.grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(0, 7),
        )

        self.weakest_stock_var.grid(
            row=6,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        self.priority_var.grid(
            row=7,
            column=0,
            sticky="ew",
            pady=(0, 8),
        )
'''

    text = replace_once(
        text,
        old_grid_block,
        new_grid_block,
        "Przeniesienie układu rankingu",
    )

    old_bind = '''        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()
'''

    new_bind = '''        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.ranking_frame.bind(
            "<Configure>",
            self._update_ranking_scrollregion,
        )

        self.ranking_canvas.bind(
            "<Configure>",
            self._update_ranking_width,
        )

        self.ranking_canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.ranking_canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.refresh()
'''

    text = replace_once(
        text,
        old_bind,
        new_bind,
        "Dodanie obsługi przewijania",
    )

    old_wrap_method = '''    def _update_wraplength(self, event):
        """Dopasowuje tekst priorytetu do szerokości panelu."""

        wraplength = max(event.width - 48, 200)

        self.priority_var.configure(
            wraplength=wraplength,
        )

        self.best_buy_var.configure(
            wraplength=wraplength,
        )


'''

    new_wrap_method = '''    def _update_wraplength(self, event):
        """Dopasowuje tekst rankingu do szerokości panelu."""

        wraplength = max(event.width - 76, 180)

        self.priority_var.configure(
            wraplength=wraplength,
        )

        self.best_buy_var.configure(
            wraplength=wraplength,
        )

        self.best_stock_var.configure(
            wraplength=wraplength,
        )

    def _update_ranking_scrollregion(self, _event=None):
        """Aktualizuje zakres przewijania rankingu."""

        self.ranking_canvas.configure(
            scrollregion=self.ranking_canvas.bbox("all"),
        )

    def _update_ranking_width(self, event):
        """Dopasowuje szerokość ramki do Canvas."""

        self.ranking_canvas.itemconfigure(
            self.ranking_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None):
        """Włącza przewijanie kółkiem nad rankingiem."""

        self.ranking_canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )

        self.ranking_canvas.bind_all(
            "<Button-4>",
            self._on_mousewheel_linux_up,
        )

        self.ranking_canvas.bind_all(
            "<Button-5>",
            self._on_mousewheel_linux_down,
        )

    def _unbind_mousewheel(self, _event=None):
        """Wyłącza globalne powiązanie kółka."""

        self.ranking_canvas.unbind_all("<MouseWheel>")
        self.ranking_canvas.unbind_all("<Button-4>")
        self.ranking_canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        """Obsługuje kółko myszy w Windows i części środowisk X11."""

        direction = -1 if event.delta > 0 else 1

        self.ranking_canvas.yview_scroll(
            direction,
            "units",
        )

    def _on_mousewheel_linux_up(self, _event):
        """Przewija ranking w górę w systemie Linux."""

        self.ranking_canvas.yview_scroll(
            -1,
            "units",
        )

    def _on_mousewheel_linux_down(self, _event):
        """Przewija ranking w dół w systemie Linux."""

        self.ranking_canvas.yview_scroll(
            1,
            "units",
        )


'''

    text = replace_once(
        text,
        old_wrap_method,
        new_wrap_method,
        "Dodanie metod przewijania",
    )

    TARGET.write_text(text, encoding="utf-8")

    print(f"Zaktualizowano: {TARGET.relative_to(ROOT)}")


def compile_file() -> None:
    """Sprawdza składnię zmienionego widgetu."""

    py_compile.compile(
        str(TARGET),
        doraise=True,
    )

    print(f"Kompilacja OK: {TARGET.relative_to(ROOT)}")


def import_test() -> None:
    """Sprawdza możliwość zaimportowania widgetu."""

    from app.dashboard.widgets.portfolio_widget import (
        PortfolioWidget,
    )

    if PortfolioWidget is None:
        raise RuntimeError("Nie udało się zaimportować widgetu.")

    print("Test importu: OK")


def main() -> None:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    backup_file()
    update_widget()
    compile_file()
    import_test()

    print()
    print("RC1.11.4 zakończony pomyślnie.")


if __name__ == "__main__":
    main()
