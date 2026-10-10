from __future__ import annotations
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = ROOT / 'deployment/windows/Inwestor.spec'
BUILD = ROOT / 'deployment/windows/build_windows.ps1'

class WindowsPackagingTests(unittest.TestCase):
    def test_spec_present(self):
        self.assertTrue(SPEC.is_file())
    def test_spec_syntax(self):
        ast.parse(SPEC.read_text(encoding='utf-8'))
    def test_spec_frontend_included(self):
        self.assertIn("'app/frontend'", SPEC.read_text(encoding='utf-8'))
    def test_spec_onedir(self):
        src = SPEC.read_text(encoding='utf-8')
        self.assertIn('COLLECT(', src)
        self.assertIn('exclude_binaries=True', src)
    def test_windows_build_script(self):
        src = BUILD.read_text(encoding='utf-8')
        self.assertIn('Windows_NT', src)
        self.assertIn('PyInstaller', src)
    def test_launcher_untouched(self):
        self.assertTrue((ROOT / 'app/windows_portable_launcher.py').is_file())

if __name__ == '__main__':
    unittest.main()
