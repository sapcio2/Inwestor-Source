from __future__ import annotations
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

CONFIG = Path(__file__).resolve().parents[1] / 'app' / 'config.py'

class Win13PathsTest(unittest.TestCase):
    def load(self, platform, environ):
        with patch.object(sys, 'platform', platform), patch.dict(os.environ, environ, clear=True):
            return runpy.run_path(str(CONFIG))

    def test_windows_localappdata(self):
        with tempfile.TemporaryDirectory() as td:
            d = self.load('win32', {'LOCALAPPDATA': td})
            base = Path(td) / 'Inwestor'
            self.assertEqual(d['USER_DATA_DIR'], base / 'data')
            self.assertEqual(d['DB_PATH'], base / 'data' / 'inwestor.db')
            self.assertEqual(d['USER_CONFIG_DIR'], base / 'config')
            self.assertEqual(d['USER_STATE_DIR'], base / 'state')
            self.assertEqual(d['XTB_DIR'], base / 'data' / 'xtb')

    def test_linux_xdg_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            d = self.load('linux', {'XDG_DATA_HOME': td+'/data', 'XDG_CONFIG_HOME': td+'/config', 'XDG_STATE_HOME': td+'/state', 'LOCALAPPDATA': td+'/unused'})
            self.assertEqual(d['USER_DATA_DIR'], Path(td)/'data'/'inwestor')
            self.assertEqual(d['USER_CONFIG_DIR'], Path(td)/'config'/'inwestor')
            self.assertEqual(d['USER_STATE_DIR'], Path(td)/'state'/'inwestor')

    def test_windows_fallback_without_localappdata(self):
        d = self.load('win32', {})
        self.assertEqual(d['USER_DATA_DIR'], Path.home()/'AppData'/'Local'/'Inwestor'/'data')

if __name__ == '__main__':
    unittest.main()
