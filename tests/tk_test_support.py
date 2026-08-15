"""Bezpieczne narzędzia do testów Tkinter uruchamianych przez unittest.

Tkinter przechowuje połączenie między obiektami Python i interpreterem Tcl.
W dużej regresji referencje do Variable/Widget mogą zostać zebrane znacznie
później niż root.destroy(). Ten helper kończy ich cykl życia deterministycznie
w głównym wątku, zanim unittest przejdzie do testów asynchronicznych.
"""

from __future__ import annotations

import gc
import tkinter as tk
from typing import Any


class TkTestCaseMixin:
    """Mixin zapewniający deterministyczne tworzenie i sprzątanie Tk."""

    root: tk.Tk

    def create_test_root(self) -> tk.Tk:
        try:
            root = tk.Tk()
            root.withdraw()
            root.update_idletasks()
        except tk.TclError as exc:
            self.skipTest(f"Brak dostępnego środowiska graficznego: {exc}")
        self.root = root
        if not getattr(self, "_tk_cleanup_registered", False):
            self.addCleanup(self.cleanup_tk)
            self._tk_cleanup_registered = True
        return root

    def cleanup_tk(self, *objects: Any) -> None:
        """Zniszcz widgety i Tcl variables, a potem wymuś GC na głównym wątku."""
        root = getattr(self, "root", None)

        for obj in objects:
            if obj is None:
                continue
            try:
                destroy = getattr(obj, "destroy", None)
                if callable(destroy) and obj is not root:
                    destroy()
            except (tk.TclError, RuntimeError):
                pass

        # Usuń referencje przechowywane przez TestCase.
        for name, value in tuple(vars(self).items()):
            if name.startswith("_outcome"):
                continue
            if value is root or isinstance(value, (tk.Misc, tk.Variable)):
                try:
                    delattr(self, name)
                except AttributeError:
                    pass

        # Zbierz Variable/Widget, dopóki interpreter Tcl nadal żyje.
        gc.collect()
        gc.collect()

        if root is not None:
            try:
                root.update_idletasks()
                root.update()
            except (tk.TclError, RuntimeError):
                pass
            try:
                root.destroy()
            except (tk.TclError, RuntimeError):
                pass

        try:
            self.root = None
        except Exception:
            pass

        gc.collect()
        gc.collect()
