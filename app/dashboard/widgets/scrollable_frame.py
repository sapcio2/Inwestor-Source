"""
Wspólna przewijana ramka Dashboardu.

Komponent zapewnia:
- Canvas,
- pionowy Scrollbar,
- automatyczny zakres przewijania,
- dopasowanie szerokości zawartości,
- lokalną obsługę kółka myszy.

Obsługa kółka nie tworzy globalnych powiązań z głównym
oknem aplikacji. Zdarzenia są przypinane wyłącznie do
elementów należących do tej ramki.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any
from weakref import WeakSet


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

        self._bound_widgets: WeakSet[tk.Misc] = WeakSet()
        self._refresh_after_id: str | None = None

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

        self.content = tk.Frame(
            self.canvas,
            background=canvas_background,
            borderwidth=0,
            highlightthickness=0,
        )
        self.content.columnconfigure(0, weight=1)

        # Alias zachowujący zgodność ze starszymi widgetami.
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
            self._schedule_refresh,
        )

        self.canvas.bind(
            "<Configure>",
            self._update_content_width,
        )

        self._bind_mousewheel(self.canvas)
        self._bind_mousewheel(self.content)
        self._bind_mousewheel(self.scrollbar)

    def _schedule_refresh(self, _event=None) -> None:
        """Planuje pojedynczą aktualizację po zakończeniu układu."""

        if self._refresh_after_id is not None:
            return

        self._refresh_after_id = self.after_idle(
            self._apply_refresh
        )

    def _apply_refresh(self) -> None:
        """Aktualizuje obszar przewijania i nowe elementy."""

        self._refresh_after_id = None

        if not self.winfo_exists():
            return

        bounding_box = self.canvas.bbox("all")

        if bounding_box is not None:
            self.canvas.configure(
                scrollregion=bounding_box,
            )

        self._bind_mousewheel_tree(self.content)

    def _update_content_width(self, event) -> None:
        """Dopasowuje szerokość zawartości do Canvas."""

        current_width = int(
            self.canvas.itemcget(
                self.canvas_window,
                "width",
            )
            or 0
        )

        if current_width == event.width:
            return

        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel_tree(self, widget: tk.Misc) -> None:
        """Przypina obsługę kółka do elementu i jego dzieci."""

        self._bind_mousewheel(widget)

        for child in widget.winfo_children():
            self._bind_mousewheel_tree(child)

    def _bind_mousewheel(self, widget: tk.Misc) -> None:
        """Przypina lokalną obsługę kółka tylko jeden raz."""

        if widget in self._bound_widgets:
            return

        widget.bind(
            "<MouseWheel>",
            self._on_mousewheel,
            add="+",
        )
        widget.bind(
            "<Button-4>",
            self._on_mousewheel_linux_up,
            add="+",
        )
        widget.bind(
            "<Button-5>",
            self._on_mousewheel_linux_down,
            add="+",
        )

        self._bound_widgets.add(widget)

    def _on_mousewheel(self, event):
        """Obsługuje kółko w Windows i części środowisk X11."""

        if event.delta == 0:
            return None

        steps = -int(event.delta / 120)

        if steps == 0:
            steps = -1 if event.delta > 0 else 1

        self.canvas.yview_scroll(
            steps,
            "units",
        )

        return "break"

    def _on_mousewheel_linux_up(self, _event):
        """Przewija zawartość w górę w systemie Linux."""

        self.canvas.yview_scroll(
            -1,
            "units",
        )

        return "break"

    def _on_mousewheel_linux_down(self, _event):
        """Przewija zawartość w dół w systemie Linux."""

        self.canvas.yview_scroll(
            1,
            "units",
        )

        return "break"

    def on_theme_changed(self, _mode: str) -> None:
        """Aktualizuje kolory po zmianie aktywnego motywu."""

        background = (
            ttk.Style().lookup("TFrame", "background")
            or "#F0F0F0"
        )

        self.apply_palette(background)

    def apply_palette(
        self,
        background: str,
    ) -> None:
        """Aktualizuje tło Canvas i przewijanej zawartości."""

        self.canvas.configure(
            background=background,
        )
        self.content.configure(
            background=background,
        )

        self.refresh_scrollregion()


    def scroll_to_top(self) -> None:
        """Przewija zawartość na samą górę."""

        self.canvas.yview_moveto(0)

    def refresh_scrollregion(self) -> None:
        """Planuje odświeżenie obszaru przewijania."""

        self._schedule_refresh()

    def destroy(self) -> None:
        """Anuluje oczekujące odświeżenie przed zamknięciem."""

        if self._refresh_after_id is not None:
            try:
                self.after_cancel(self._refresh_after_id)
            except tk.TclError:
                pass

            self._refresh_after_id = None

        super().destroy()
