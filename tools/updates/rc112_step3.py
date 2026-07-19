"""
RC1.12.3

Migruje DecisionWidget do wspólnego komponentu ScrollableFrame.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "app/dashboard/widgets/decision_widget.py"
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
    """Tworzy kopię bezpieczeństwa DecisionWidget."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    backup = (
        BACKUP_DIR
        / "decision_widget_before_rc112_step3.py"
    )

    shutil.copy2(TARGET, backup)

    print(f"Backup: {backup.relative_to(ROOT)}")


def update_widget() -> None:
    """Przenosi DecisionWidget do ScrollableFrame."""

    text = TARGET.read_text(encoding="utf-8")

    text = replace_once(
        text,
        """from app.core.services.decision_service import decision_service
""",
        """from app.core.services.decision_service import decision_service
from app.dashboard.widgets.scrollable_frame import ScrollableFrame
""",
        "Dodanie importu ScrollableFrame",
    )

    old_scroll_setup = '''        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            height=220,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.content_frame = ttk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content_frame,
            anchor="nw",
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set,
        )

        self.canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
            padx=(6, 0),
        )

        self.content_frame.columnconfigure(0, weight=1)

        self.content_frame.bind(
            "<Configure>",
            self._update_scrollregion,
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_content,
        )

        self.canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.refresh()
'''

    new_scroll_setup = '''        self.scrollable = ScrollableFrame(
            self,
            canvas_height=220,
        )
        self.scrollable.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        # Alias pozostawiony dla czytelnej logiki refresh().
        self.content_frame = self.scrollable.content

        self.refresh()
'''

    text = replace_once(
        text,
        old_scroll_setup,
        new_scroll_setup,
        "Zastąpienie lokalnego mechanizmu przewijania",
    )

    old_scroll_methods = '''    def _update_scrollregion(self, _event=None):
        """Aktualizuje obszar przewijania."""

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all"),
        )

    def _resize_content(self, event):
        """Dopasowuje szerokość zawartości do panelu."""

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None):
        """Włącza przewijanie kółkiem myszy nad panelem."""

        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )
        self.canvas.bind_all(
            "<Button-4>",
            self._on_mousewheel_linux_up,
        )
        self.canvas.bind_all(
            "<Button-5>",
            self._on_mousewheel_linux_down,
        )

    def _unbind_mousewheel(self, _event=None):
        """Wyłącza przechwytywanie kółka poza panelem."""

        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(
            int(-event.delta / 120),
            "units",
        )

    def _on_mousewheel_linux_up(self, _event):
        self.canvas.yview_scroll(-1, "units")

    def _on_mousewheel_linux_down(self, _event):
        self.canvas.yview_scroll(1, "units")

'''

    text = replace_once(
        text,
        old_scroll_methods,
        "",
        "Usunięcie powielonej obsługi przewijania",
    )

    text = replace_once(
        text,
        '''        self.canvas.yview_moveto(0)
        self._update_scrollregion()
''',
        '''        self.scrollable.scroll_to_top()
        self.scrollable.refresh_scrollregion()
''',
        "Aktualizacja końca metody refresh",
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
    """Sprawdza import DecisionWidget."""

    from app.dashboard.widgets.decision_widget import DecisionWidget

    if DecisionWidget.__name__ != "DecisionWidget":
        raise RuntimeError(
            "Nie udało się poprawnie zaimportować DecisionWidget."
        )

    print("Test importu: OK")


def main() -> None:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    backup_file()
    update_widget()
    compile_file()
    import_test()

    print()
    print("RC1.12.3 zakończony pomyślnie.")
    print("DecisionWidget korzysta teraz ze ScrollableFrame.")


if __name__ == "__main__":
    main()
