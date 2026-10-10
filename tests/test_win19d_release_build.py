from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'deployment' / 'windows' / 'release_win19d.ps1'


class Win19dReleaseBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SCRIPT.read_text(encoding='utf-8-sig')

    def test_native_windows_only(self):
        self.assertIn("$env:OS -ne 'Windows_NT'", self.source)

    def test_git_checkpoint_and_clean_tree_guards(self):
        for token in (
            "Test-Path -LiteralPath $gitDir",
            "Get-Command git -ErrorAction SilentlyContinue",
            "904f037",
            "rc1-etap-1-dashboard",
            "git diff --quiet --exit-code",
            "git diff --cached --quiet --exit-code",
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.source)

    def test_archive_fallback_requires_approved_source(self):
        for token in (
            'WIN19D_WINDOWS_UPDATE.zip',
            'e951cd01a711c1c08f8675a1ae0c7c7dea7c15772c1c61578cbbd143d92c1713',
            'Get-FileHash -LiteralPath $archive -Algorithm SHA256',
            'Source differs from approved archive',
            'Unexpected source archive entry',
            'Missing approved archive entry',
            'Archive mode verifies five changed files',
        ):
            with self.subTest(token=token):
                self.assertIn(token, self.source)
        self.assertIn("if (Test-Path -LiteralPath $gitDir)", self.source)
        self.assertIn("if (-not $git) { throw", self.source)

    def test_no_overwrite_guard(self):
        for token in (
            'Existing release will not be overwritten',
            'Inwestor_5_Windows_Standard_WIN10_x64.zip',
            'Inwestor_5_Windows_USB_WIN10_x64.zip',
        ):
            self.assertIn(token, self.source)

    def test_build_package_verify_order(self):
        src = self.source
        self.assertLess(
            src.index("& (Join-Path $root 'deployment\\windows\\build_windows.ps1')"),
            src.index("& (Join-Path $root 'deployment\\windows\\package_win19b.ps1')"),
        )
        self.assertLess(
            src.index("& (Join-Path $root 'deployment\\windows\\package_win19b.ps1')"),
            src.index("& (Join-Path $root 'deployment\\windows\\verify_win19c.ps1')"),
        )

    def test_yfinance_api_and_native_python(self):
        self.assertIn('sys.version_info[:2] == (3,13)', self.source)
        self.assertIn('struct.calcsize(chr(80)) == 8', self.source)
        self.assertIn('sys.platform == chr(119)+chr(105)+chr(110)+chr(51)+chr(50)', self.source)
        expected = {
            'set_tz_cache_location': 'yf',
            'set_cache_location': 'yf.cache',
        }
        for method, target in expected.items():
            encoded = '+'.join(f'chr({ord(c)})' for c in method)
            with self.subTest(method=method):
                self.assertIn(f'hasattr({target},{encoded})', self.source)

    def test_no_auto_commit(self):
        self.assertNotIn('git commit', self.source)
        self.assertNotIn('git add', self.source)

    def test_release_source_is_bom_utf8_lf(self):
        data = SCRIPT.read_bytes()
        self.assertTrue(data.startswith(b'\xef\xbb\xbf'))
        self.assertNotIn(b'\r', data)


if __name__ == '__main__':
    unittest.main()
