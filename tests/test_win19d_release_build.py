from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'deployment' / 'windows' / 'release_win19d.ps1'

class Win19dReleaseBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding='utf-8')

    def test_native_windows_only(self):
        self.assertIn("$env:OS -ne 'Windows_NT'", self.source)

    def test_commit_and_clean_tree_guards(self):
        for token in ('3d0b8eb', 'rc1-etap-1-dashboard', 'git diff --quiet', 'git diff --cached --quiet'):
            self.assertIn(token, self.source)

    def test_no_overwrite_guard(self):
        self.assertIn('Existing release will not be overwritten', self.source)
        self.assertIn('Inwestor_5_Windows_Standard_WIN10_x64.zip', self.source)
        self.assertIn('Inwestor_5_Windows_USB_WIN10_x64.zip', self.source)

    def test_build_package_verify_order(self):
        src = self.source
        self.assertLess(src.index("& (Join-Path $root 'deployment\\windows\\build_windows.ps1')"), src.index("& (Join-Path $root 'deployment\\windows\\package_win19b.ps1')"))
        self.assertLess(src.index("& (Join-Path $root 'deployment\\windows\\package_win19b.ps1')"), src.index("& (Join-Path $root 'deployment\\windows\\verify_win19c.ps1')"))

    def test_yfinance_api_and_native_python(self):
        self.assertIn('set_tz_cache_location', self.source)
        self.assertIn('set_cache_location', self.source)
        self.assertIn('sys.version_info[:2] == (3,13)', self.source)

    def test_no_auto_commit(self):
        self.assertNotIn('git commit', self.source)
        self.assertNotIn('git add', self.source)
