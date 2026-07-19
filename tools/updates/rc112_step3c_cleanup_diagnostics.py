"""
RC1.12.3c

Usuwa tymczasową diagnostykę RC1.12.3a.

Pozostawia:
- migrację EventsWidget,
- migrację DecisionWidget,
- poprawioną obsługę kółka myszy z RC1.12.3b.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

DASHBOARD = ROOT / "app/dashboard/dashboard.py"
SCROLLABLE = ROOT / "app/dashboard/widgets/scrollable_frame.py"

BACKUP_DIR = ROOT / "tools/backups"

DASHBOARD_BEFORE_DIAGNOSTICS = (
    BACKUP_DIR
    / "dashboard_before_rc112_step3a_diagnostics.py"
)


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


def make_cleanup_backups() -> None:
    """Zapisuje stan plików bezpośrednio przed sprzątaniem."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    dashboard_backup = (
        BACKUP_DIR
        / "dashboard_before_rc112_step3c_cleanup.py"
    )

    scrollable_backup = (
        BACKUP_DIR
        / "scrollable_frame_before_rc112_step3c_cleanup.py"
    )

    shutil.copy2(DASHBOARD, dashboard_backup)
    shutil.copy2(SCROLLABLE, scrollable_backup)

    print(f"Backup: {dashboard_backup.relative_to(ROOT)}")
    print(f"Backup: {scrollable_backup.relative_to(ROOT)}")


def restore_dashboard() -> None:
    """Przywraca Dashboard sprzed dodania pomiarów czasu."""

    if not DASHBOARD_BEFORE_DIAGNOSTICS.exists():
        raise FileNotFoundError(
            "Brak kopii Dashboardu sprzed diagnostyki: "
            f"{DASHBOARD_BEFORE_DIAGNOSTICS}"
        )

    shutil.copy2(
        DASHBOARD_BEFORE_DIAGNOSTICS,
        DASHBOARD,
    )

    print(
        "Przywrócono bez diagnostyki: "
        f"{DASHBOARD.relative_to(ROOT)}"
    )


def cleanup_scrollable_frame() -> None:
    """Usuwa wyłącznie kod diagnostyczny ze ScrollableFrame."""

    text = SCROLLABLE.read_text(encoding="utf-8")

    text = replace_once(
        text,
        '''class ScrollableFrame(ttk.Frame):
    """Ramka z pionowo przewijaną zawartością."""

    _diagnostic_counter = 0

''',
        '''class ScrollableFrame(ttk.Frame):
    """Ramka z pionowo przewijaną zawartością."""

''',
        "Usunięcie licznika klasowego diagnostyki",
    )

    text = replace_once(
        text,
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
        '''        super().__init__(parent, **kwargs)

        self.columnconfigure(0, weight=1)
''',
        "Usunięcie liczników instancji",
    )

    text = replace_once(
        text,
        '''        # Wynik pojawi się po ustabilizowaniu układu okna.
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

''',
        "",
        "Usunięcie opóźnionego raportu diagnostycznego",
    )

    text = replace_once(
        text,
        '''    def _update_scrollregion(self, _event=None) -> None:
        """Aktualizuje zakres przewijania po zmianie zawartości."""

        self._scrollregion_calls += 1

        bounding_box = self.canvas.bbox("all")
''',
        '''    def _update_scrollregion(self, _event=None) -> None:
        """Aktualizuje zakres przewijania po zmianie zawartości."""

        bounding_box = self.canvas.bbox("all")
''',
        "Usunięcie licznika scrollregion",
    )

    text = replace_once(
        text,
        '''    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        self._content_width_calls += 1

        self.canvas.itemconfigure(
''',
        '''    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        self.canvas.itemconfigure(
''',
        "Usunięcie licznika zmian szerokości",
    )

    SCROLLABLE.write_text(text, encoding="utf-8")

    print(
        f"Usunięto diagnostykę: {SCROLLABLE.relative_to(ROOT)}"
    )


def validate_cleanup() -> None:
    """Sprawdza, czy diagnostyka została usunięta."""

    dashboard_text = DASHBOARD.read_text(encoding="utf-8")
    scrollable_text = SCROLLABLE.read_text(encoding="utf-8")

    forbidden_dashboard = (
        "perf_counter",
        "[DASHBOARD START]",
        "_create_timed_widget",
        "dashboard_started_at",
    )

    forbidden_scrollable = (
        "[SCROLL DIAG",
        "_diagnostic_counter",
        "_diagnostic_id",
        "_diagnostic_owner",
        "_scrollregion_calls",
        "_content_width_calls",
        "_print_diagnostics",
    )

    leftovers = []

    for value in forbidden_dashboard:
        if value in dashboard_text:
            leftovers.append(
                f"dashboard.py: {value}"
            )

    for value in forbidden_scrollable:
        if value in scrollable_text:
            leftovers.append(
                f"scrollable_frame.py: {value}"
            )

    if leftovers:
        raise RuntimeError(
            "Pozostały elementy diagnostyczne:\n- "
            + "\n- ".join(leftovers)
        )

    required_mousewheel_elements = (
        "_install_mousewheel_bindings",
        "_owns_event",
        "_remove_mousewheel_bindings",
        "_on_destroy",
    )

    missing = [
        value
        for value in required_mousewheel_elements
        if value not in scrollable_text
    ]

    if missing:
        raise RuntimeError(
            "Podczas sprzątania utracono poprawkę kółka myszy: "
            + ", ".join(missing)
        )

    if (
        "bind_all(" in scrollable_text
        or "unbind_all(" in scrollable_text
    ):
        raise RuntimeError(
            "W ScrollableFrame ponownie pojawiło się "
            "bind_all/unbind_all."
        )

    print("Kontrola usunięcia diagnostyki: OK")
    print("Kontrola poprawki kółka myszy: OK")


def compile_files() -> None:
    """Sprawdza składnię zmienionych plików."""

    files = (
        DASHBOARD,
        SCROLLABLE,
        ROOT / "app/dashboard/widgets/events_widget.py",
        ROOT / "app/dashboard/widgets/decision_widget.py",
    )

    for path in files:
        py_compile.compile(
            str(path),
            doraise=True,
        )

        print(f"Kompilacja OK: {path.relative_to(ROOT)}")


def import_test() -> None:
    """Sprawdza import najważniejszych elementów Dashboardu."""

    from app.dashboard.dashboard import DashboardFrame
    from app.dashboard.widgets.decision_widget import DecisionWidget
    from app.dashboard.widgets.events_widget import EventsWidget
    from app.dashboard.widgets.scrollable_frame import ScrollableFrame

    classes = (
        DashboardFrame,
        DecisionWidget,
        EventsWidget,
        ScrollableFrame,
    )

    for widget_class in classes:
        if not isinstance(widget_class.__name__, str):
            raise RuntimeError(
                f"Niepoprawny import: {widget_class}"
            )

    print("Test importów: OK")


def main() -> None:
    for path in (DASHBOARD, SCROLLABLE):
        if not path.exists():
            raise FileNotFoundError(path)

    make_cleanup_backups()
    restore_dashboard()
    cleanup_scrollable_frame()
    validate_cleanup()
    compile_files()
    import_test()

    print()
    print("RC1.12.3c zakończony pomyślnie.")
    print("Diagnostyka została usunięta.")
    print("Poprawiona obsługa kółka myszy została zachowana.")


if __name__ == "__main__":
    main()
