import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

CONFIG = Path(__file__).resolve().parents[1] / "app/config.py"

def load(platform, frozen, exe, local):
    spec=importlib.util.spec_from_file_location("win18a_config",CONFIG)
    mod=importlib.util.module_from_spec(spec)
    with patch.object(sys,"platform",platform), patch.object(sys,"executable",str(exe)), patch.object(sys,"frozen",frozen,create=True), patch.dict(os.environ,{"LOCALAPPDATA":str(local)},clear=False):
        spec.loader.exec_module(mod)
    return mod

class Win18aTests(unittest.TestCase):
    def test_standard_windows(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d)
            m=load("win32",True,b/"App/Inwestor.exe",b/"Local")
            self.assertEqual(m.DB_PATH,b/"Local/Inwestor/data/inwestor.db")
    def test_usb_windows(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d); (b/"App").mkdir(); (b/"App/portable.mode").touch()
            m=load("win32",True,b/"App/Inwestor.exe",b/"Local")
            self.assertEqual(m.DB_PATH,b/"App/Data/data/inwestor.db")
            self.assertEqual(m.XTB_DIR,b/"App/Data/data/xtb")
            self.assertEqual(m.LOG_DIR,b/"App/Data/state/logs")
            self.assertEqual(m.USER_CONFIG_PATH,b/"App/Data/config/config.json")
    def test_source_windows_ignores_marker(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d); (b/"App").mkdir(); (b/"App/portable.mode").touch()
            m=load("win32",False,b/"App/python.exe",b/"Local")
            self.assertEqual(m.DB_PATH,b/"Local/Inwestor/data/inwestor.db")
    def test_linux_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d); (b/"App").mkdir(); (b/"App/portable.mode").touch()
            m=load("linux",True,b/"App/Inwestor.exe",b/"Local")
            self.assertEqual(m.DB_PATH,m.XDG_DATA_HOME/"inwestor/inwestor.db")
