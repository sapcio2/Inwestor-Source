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

        self._install_mousewheel_bindings()

        self.bind(
            "<Destroy>",
            self._on_destroy,
            add="+",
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

    def _install_mousewheel_bindings(self) -> None:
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

    def scroll_to_top(self) -> None:
        """Przewija zawartość na samą górę."""

        self.canvas.yview_moveto(0)

    def refresh_scrollregion(self) -> None:
        """Wymusza ponowne obliczenie obszaru przewijania."""

        self.update_idletasks()
        self._update_scrollregion()
