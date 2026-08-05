"""Kontrakt infrastruktury testów Tkinter."""

from __future__ import annotations

import gc
import tkinter as tk
import unittest
import weakref

from tests.tk_test_support import TkTestCaseMixin


class TkCleanupContractTests(TkTestCaseMixin, unittest.TestCase):
    def test_cleanup_releases_widget_and_variable_references(self):
        self.create_test_root()
        frame = tk.Frame(self.root)
        variable = tk.StringVar(master=self.root, value="test")
        label = tk.Label(frame, textvariable=variable)
        frame.pack()
        label.pack()
        self.root.update_idletasks()

        frame_ref = weakref.ref(frame)
        label_ref = weakref.ref(label)
        variable_ref = weakref.ref(variable)

        self.cleanup_tk(frame, label)
        frame = None
        label = None
        variable = None
        gc.collect()

        self.assertIsNone(frame_ref())
        self.assertIsNone(label_ref())
        self.assertIsNone(variable_ref())
