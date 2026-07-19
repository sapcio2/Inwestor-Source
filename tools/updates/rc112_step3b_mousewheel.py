"""
RC1.12.3b

Naprawia obsługę kółka myszy w ScrollableFrame.

Najważniejsze zmiany:
- brak bind_all() i unbind_all(),
- brak rywalizacji pomiędzy kilkoma ScrollableFrame,
- zdarzenie trafia wyłącznie do panelu znajdującego się pod kursorem,
- obsługa Linux/X11 oraz Windows,
- sprzątanie powiązań po zniszczeniu komponentu.
"""

from __future__ import annotations

import py_compile
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TARGET = ROOT / "app/dashboard/widgets/scrollable_frame.py"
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


def make_backup() -> None:
    """Tworzy kopię bezpieczeństwa komponentu."""

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    backup = (
        BACKUP_DIR
        / "scrollable_frame_before_rc112_step3b.py"
    )

    shutil.copy2(TARGET, backup)

    print(f"Backup: {backup.relative_to(ROOT)}")


def update_scrollable_frame() -> None:
    """Wprowadza lokalne kierowanie zdarzeń kółka myszy."""

    text = TARGET.read_text(encoding="utf-8")

    old_bindings = '''        self.canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.content.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.content.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )
'''

    new_bindings = '''        self._install_mousewheel_bindings()

        self.bind(
            "<Destroy>",
            self._on_destroy,
            add="+",
        )
'''

    text = replace_once(
        text,
        old_bindings,
        new_bindings,
        "Zastąpienie powiązań Enter/Leave",
    )

    old_methods = '''    def _bind_mousewheel(self, _event=None) -> None:
        """Włącza obsługę kółka po wejściu kursora."""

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

    def _unbind_mousewheel(self, _event=None) -> None:
        """Wyłącza obsługę kółka po opuszczeniu komponentu."""

        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event) -> None:
        """Obsługuje kółko myszy w Windows i części środowisk X11."""

        if event.delta == 0:
            return

        direction = -1 if event.delta > 0 else 1

        self.canvas.yview_scroll(
            direction,
            "units",
        )

    def _on_mousewheel_linux_up(self, _event=None) -> None:
        """Przewija zawartość w górę w systemie Linux."""

        self.canvas.yview_scroll(
            -1,
            "units",
        )

    def _on_mousewheel_linux_down(self, _event=None) -> None:
        """Przewija zawartość w dół w systemie Linux."""

        self.canvas.yview_scroll(
            1,
            "units",
        )
'''

    new_methods = '''    def _install_mousewheel_bindings(self) -> None:
        """Podpina zdarzenia kółka do głównego okna aplikacji.

        Każda instancja otrzymuje zdarzenie, ale reaguje wyłącznie
        wtedy, gdy znajduje się bezpośrednio pod kursorem.
        """

        self._wheel_bind_target = self.winfo_toplevel()
        self._wheel_binding_ids: dict[str, str] = {}

        callbacks = {
            "<MouseWheel>": self._on_mousewheel,
            "<Button-4>": self._on_mousewheel_linux_up,
            "<Button-5>": self._on_mousewheel_linux_down,
        }

        for sequence, callback in callbacks.items():
            binding_id = self._wheel_bind_target.bind(
                sequence,
                callback,
                add="+",
            )

            if binding_id:
                self._wheel_binding_ids[sequence] = binding_id

    def _owns_event(self, event) -> bool:
        """Sprawdza, czy zdarzenie pochodzi z tej przewijanej ramki.

        W przypadku zagnieżdżonych ramek zdarzenie obsługuje
        najbliższy ScrollableFrame znajdujący się pod kursorem.
        """

        widget = getattr(event, "widget", None)

        while widget is not None:
            if isinstance(widget, ScrollableFrame):
                return widget is self

            widget = getattr(widget, "master", None)

        return False

    def _on_mousewheel(self, event):
        """Obsługuje kółko myszy w Windows i części środowisk X11."""

        if not self._owns_event(event):
            return None

        if event.delta == 0:
            return None

        direction = -1 if event.delta > 0 else 1

        self.canvas.yview_scroll(
            direction,
            "units",
        )

        return "break"

    def _on_mousewheel_linux_up(self, event):
        """Przewija zawartość w górę w systemie Linux."""

        if not self._owns_event(event):
            return None

        self.canvas.yview_scroll(
            -1,
            "units",
        )

        return "break"

    def _on_mousewheel_linux_down(self, event):
        """Przewija zawartość w dół w systemie Linux."""

        if not self._owns_event(event):
            return None

        self.canvas.yview_scroll(
            1,
            "units",
        )

        return "break"

    def _remove_mousewheel_bindings(self) -> None:
        """Usuwa powiązania utworzone przez tę instancję."""

        bind_target = getattr(
            self,
            "_wheel_bind_target",
            None,
        )

        binding_ids = getattr(
            self,
            "_wheel_binding_ids",
            {},
        )

        if bind_target is None:
            return

        for sequence, binding_id in binding_ids.items():
            try:
                bind_target.unbind(
                    sequence,
                    binding_id,
                )
            except Exception:
                # Okno może być już w trakcie zamykania.
                pass

        self._wheel_binding_ids.clear()

    def _on_destroy(self, event) -> None:
        """Sprząta powiązania po zniszczeniu komponentu."""

        if event.widget is not self:
            return

        self._remove_mousewheel_bindings()
'''

    text = replace_once(
        text,
        old_methods,
        new_methods,
        "Przebudowa obsługi kółka myszy",
    )

    TARGET.write_text(text, encoding="utf-8")

    print(f"Zaktualizowano: {TARGET.relative_to(ROOT)}")


def validate_source() -> None:
    """Sprawdza, czy nie pozostały globalne powiązania."""

    text = TARGET.read_text(encoding="utf-8")

    forbidden = (
        "bind_all(",
        "unbind_all(",
        "_bind_mousewheel",
        "_unbind_mousewheel",
    )

    leftovers = [
        value
        for value in forbidden
        if value in text
    ]

    if leftovers:
        raise RuntimeError(
            "Pozostały niepożądane elementy: "
            + ", ".join(leftovers)
        )

    print("Kontrola bind_all/unbind_all: OK")


def compile_file() -> None:
    """Sprawdza składnię komponentu."""

    py_compile.compile(
        str(TARGET),
        doraise=True,
    )

    print(f"Kompilacja OK: {TARGET.relative_to(ROOT)}")


def main() -> None:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    make_backup()
    update_scrollable_frame()
    validate_source()
    compile_file()

    print()
    print("RC1.12.3b zakończony pomyślnie.")
    print("Obsługa kółka nie używa już bind_all/unbind_all.")
    print("Uruchom aplikację i przetestuj oba przewijane panele.")


if __name__ == "__main__":
    main()
