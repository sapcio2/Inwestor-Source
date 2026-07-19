"""
RC1.12.3a — diagnostyka Dashboardu.

Tymczasowo mierzy:
- czas tworzenia widgetów Dashboardu,
- liczbę zdarzeń aktualizacji ScrollableFrame.

Kod diagnostyczny zostanie usunięty po ustaleniu przyczyny.
"""

from __future__ import annotations

import py_compile
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

DASHBOARD = ROOT / "app/dashboard/dashboard.py"
SCROLLABLE = ROOT / "app/dashboard/widgets/scrollable_frame.py"

BACKUP_DIR = ROOT / "tools/backups"


def replace_once(
    text: str,
    old: str,
    new: str,
    description: str,
) -> str:
    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{description}: oczekiwano 1 wystąpienia, "
            f"znaleziono {count}."
        )

    return text.replace(old, new, 1)


def make_backups() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    dashboard_backup = (
        BACKUP_DIR
        / "dashboard_before_rc112_step3a_diagnostics.py"
    )
    scrollable_backup = (
        BACKUP_DIR
        / "scrollable_frame_before_rc112_step3a_diagnostics.py"
    )

    shutil.copy2(DASHBOARD, dashboard_backup)
    shutil.copy2(SCROLLABLE, scrollable_backup)

    print(f"Backup: {dashboard_backup.relative_to(ROOT)}")
    print(f"Backup: {scrollable_backup.relative_to(ROOT)}")


def update_dashboard() -> None:
    text = DASHBOARD.read_text(encoding="utf-8")

    text = replace_once(
        text,
        """from tkinter import ttk
""",
        """from time import perf_counter
from tkinter import ttk
""",
        "Dodanie perf_counter",
    )

    text = replace_once(
        text,
        '''    def _build(self):
''',
        '''    def _create_timed_widget(
        self,
        name,
        widget_class,
        parent,
        **kwargs,
    ):
        """Tworzy widget i wypisuje czas jego inicjalizacji."""

        started_at = perf_counter()

        widget = widget_class(
            parent,
            **kwargs,
        )

        elapsed = perf_counter() - started_at

        print(
            f"[DASHBOARD START] "
            f"{name:<24} {elapsed:>7.3f} s"
        )

        return widget

    def _build(self):
        dashboard_started_at = perf_counter()
''',
        "Dodanie funkcji pomiarowej",
    )

    replacements = [
        (
            '''        self.status_widget = StatusWidget(
            self.left_column,
            priority_engine=self.priority_engine,
        )
''',
            '''        self.status_widget = self._create_timed_widget(
            "StatusWidget",
            StatusWidget,
            self.left_column,
            priority_engine=self.priority_engine,
        )
''',
            "Pomiar StatusWidget",
        ),
        (
            '''        self.portfolio_widget = PortfolioWidget(
            self.left_column,
        )
''',
            '''        self.portfolio_widget = self._create_timed_widget(
            "PortfolioWidget",
            PortfolioWidget,
            self.left_column,
        )
''',
            "Pomiar PortfolioWidget",
        ),
        (
            '''        self.central_decision_panel = CentralDecisionPanel(
            self.middle_column,
        )
''',
            '''        self.central_decision_panel = self._create_timed_widget(
            "CentralDecisionPanel",
            CentralDecisionPanel,
            self.middle_column,
        )
''',
            "Pomiar CentralDecisionPanel",
        ),
        (
            '''        self.decision_widget = DecisionWidget(
            self.middle_column,
        )
''',
            '''        self.decision_widget = self._create_timed_widget(
            "DecisionWidget",
            DecisionWidget,
            self.middle_column,
        )
''',
            "Pomiar DecisionWidget",
        ),
        (
            '''        self.purchase_widget = PurchaseWidget(
            self.right_column,
        )
''',
            '''        self.purchase_widget = self._create_timed_widget(
            "PurchaseWidget",
            PurchaseWidget,
            self.right_column,
        )
''',
            "Pomiar PurchaseWidget",
        ),
        (
            '''        self.events_widget = EventsWidget(
            self.right_column,
        )
''',
            '''        self.events_widget = self._create_timed_widget(
            "EventsWidget",
            EventsWidget,
            self.right_column,
        )
''',
            "Pomiar EventsWidget",
        ),
    ]

    for old, new, description in replacements:
        text = replace_once(
            text,
            old,
            new,
            description,
        )

    text = replace_once(
        text,
        '''        self.events_widget.pack(
            fill="both",
            expand=True,
        )

    def refresh(self):
''',
        '''        self.events_widget.pack(
            fill="both",
            expand=True,
        )

        dashboard_elapsed = perf_counter() - dashboard_started_at

        print(
            f"[DASHBOARD START] "
            f"{'RAZEM':<24} {dashboard_elapsed:>7.3f} s"
        )

    def refresh(self):
''',
        "Dodanie łącznego czasu Dashboardu",
    )

    DASHBOARD.write_text(text, encoding="utf-8")

    print(f"Zaktualizowano: {DASHBOARD.relative_to(ROOT)}")


def update_scrollable_frame() -> None:
    text = SCROLLABLE.read_text(encoding="utf-8")

    text = replace_once(
        text,
        '''class ScrollableFrame(ttk.Frame):
    """Ramka z pionowo przewijaną zawartością."""

''',
        '''class ScrollableFrame(ttk.Frame):
    """Ramka z pionowo przewijaną zawartością."""

    _diagnostic_counter = 0

''',
        "Dodanie licznika klasowego",
    )

    text = replace_once(
        text,
        '''        super().__init__(parent, **kwargs)

        self.columnconfigure(0, weight=1)
''',
        '''        super().__init__(parent, **kwargs)

        type(self)._diagnostic_counter += 1
        self._diagnostic_id = type(self)._diagnostic_counter

        self._scrollregion_calls = 0
        self._content_width_calls = 0

        try:
            self._diagnostic_owner = parent.cget("text")
        except Exception:
            self._diagnostic_owner = parent.winfo_class()

        self.columnconfigure(0, weight=1)
''',
        "Dodanie liczników instancji",
    )

    text = replace_once(
        text,
        '''        self.content.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

    def _update_scrollregion(self, _event=None) -> None:
''',
        '''        self.content.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        # Wynik pojawi się po ustabilizowaniu układu okna.
        self.after(
            6000,
            self._print_diagnostics,
        )

    def _print_diagnostics(self) -> None:
        """Wypisuje liczbę zdarzeń układu dla komponentu."""

        print(
            f"[SCROLL DIAG #{self._diagnostic_id}] "
            f"{self._diagnostic_owner} | "
            f"scrollregion={self._scrollregion_calls}, "
            f"width={self._content_width_calls}"
        )

    def _update_scrollregion(self, _event=None) -> None:
''',
        "Dodanie raportu diagnostycznego",
    )

    text = replace_once(
        text,
        '''    def _update_scrollregion(self, _event=None) -> None:
        """Aktualizuje zakres przewijania po zmianie zawartości."""

        bounding_box = self.canvas.bbox("all")
''',
        '''    def _update_scrollregion(self, _event=None) -> None:
        """Aktualizuje zakres przewijania po zmianie zawartości."""

        self._scrollregion_calls += 1

        bounding_box = self.canvas.bbox("all")
''',
        "Liczenie aktualizacji scrollregion",
    )

    text = replace_once(
        text,
        '''    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        self.canvas.itemconfigure(
''',
        '''    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        self._content_width_calls += 1

        self.canvas.itemconfigure(
''',
        "Liczenie aktualizacji szerokości",
    )

    SCROLLABLE.write_text(text, encoding="utf-8")

    print(f"Zaktualizowano: {SCROLLABLE.relative_to(ROOT)}")


def compile_files() -> None:
    for path in (DASHBOARD, SCROLLABLE):
        py_compile.compile(
            str(path),
            doraise=True,
        )

        print(f"Kompilacja OK: {path.relative_to(ROOT)}")


def main() -> None:
    make_backups()
    update_dashboard()
    update_scrollable_frame()
    compile_files()

    print()
    print("RC1.12.3a — diagnostyka została włączona.")
    print("Uruchom aplikację i poczekaj co najmniej 10 sekund.")
    print("Następnie skopiuj komunikaty [DASHBOARD START]")
    print("oraz [SCROLL DIAG] z terminala.")


if __name__ == "__main__":
    main()
