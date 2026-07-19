"""
RC1.12.1

Tworzy wspólny komponent ScrollableFrame dla widgetów Dashboardu.

Ten krok nie zmienia istniejących widgetów.
"""

from __future__ import annotations

import py_compile
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TARGET = (
    ROOT
    / "app/dashboard/widgets/scrollable_frame.py"
)


SCROLLABLE_FRAME_SOURCE = '''\
"""
Wspólna przewijana ramka Dashboardu.

Komponent ukrywa szczegóły obsługi:
- Canvas,
- pionowego Scrollbara,
- obszaru przewijania,
- dopasowania szerokości zawartości,
- kółka myszy w Linuxie i Windows.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any


class ScrollableFrame(ttk.Frame):
    """Ramka z pionowo przewijaną zawartością."""

    def __init__(
        self,
        parent: Any,
        *,
        canvas_height: int | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(parent, **kwargs)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        canvas_background = (
            ttk.Style().lookup("TFrame", "background")
            or "#F0F0F0"
        )

        canvas_options: dict[str, Any] = {
            "highlightthickness": 0,
            "borderwidth": 0,
            "background": canvas_background,
        }

        if canvas_height is not None:
            canvas_options["height"] = canvas_height

        self.canvas = tk.Canvas(
            self,
            **canvas_options,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.content = ttk.Frame(self.canvas)
        self.content.columnconfigure(0, weight=1)

        # Alias zgodny z nazwami używanymi w starszych widgetach.
        self.content_frame = self.content

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content,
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
        )

        self.content.bind(
            "<Configure>",
            self._update_scrollregion,
        )

        self.canvas.bind(
            "<Configure>",
            self._update_content_width,
        )

        self.canvas.bind(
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

    def _update_scrollregion(self, _event=None) -> None:
        """Aktualizuje zakres przewijania po zmianie zawartości."""

        bounding_box = self.canvas.bbox("all")

        if bounding_box is not None:
            self.canvas.configure(
                scrollregion=bounding_box,
            )

    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None) -> None:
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

    def scroll_to_top(self) -> None:
        """Przewija zawartość na samą górę."""

        self.canvas.yview_moveto(0)

    def refresh_scrollregion(self) -> None:
        """Wymusza ponowne obliczenie obszaru przewijania."""

        self.update_idletasks()
        self._update_scrollregion()
'''


def create_component() -> None:
    """Tworzy plik wspólnego komponentu."""

    if TARGET.exists():
        raise FileExistsError(
            f"Plik już istnieje: {TARGET.relative_to(ROOT)}"
        )

    TARGET.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    TARGET.write_text(
        SCROLLABLE_FRAME_SOURCE,
        encoding="utf-8",
    )

    print(
        "Utworzono: "
        f"{TARGET.relative_to(ROOT)}"
    )


def compile_component() -> None:
    """Sprawdza składnię komponentu."""

    py_compile.compile(
        str(TARGET),
        doraise=True,
    )

    print(
        "Kompilacja OK: "
        f"{TARGET.relative_to(ROOT)}"
    )


def import_test() -> None:
    """Sprawdza import komponentu bez tworzenia okna."""

    from app.dashboard.widgets.scrollable_frame import (
        ScrollableFrame,
    )

    if ScrollableFrame.__name__ != "ScrollableFrame":
        raise RuntimeError(
            "Nieprawidłowa klasa komponentu."
        )

    print("Test importu: OK")


def main() -> None:
    create_component()
    compile_component()
    import_test()

    print()
    print("RC1.12.1 zakończony pomyślnie.")
    print(
        "Istniejące widgety nie zostały zmienione."
    )


if __name__ == "__main__":
    main()
