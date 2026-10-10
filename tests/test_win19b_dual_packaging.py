from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'deployment/windows/package_win19b.ps1'


class Win19bContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps = SCRIPT.read_text(encoding='utf-8')

    def test_dual_archives(self):
        self.assertIn("@('Standard','USB')", self.ps)
        self.assertIn('Inwestor_5_Windows_{0}_WIN10_x64.zip', self.ps)

    def test_marker_usb_only(self):
        self.assertIn("if ($mode -eq 'USB')", self.ps)
        self.assertIn("'portable.mode'", self.ps)
        self.assertIn("$hasMarker -ne ($mode -eq 'USB')", self.ps)

    def test_no_private_data(self):
        self.assertIn("'xtb'", self.ps)
        self.assertIn("'Data'", self.ps)
        # sqlite3 is a member of the extension filter, not a standalone string literal.
        self.assertRegex(self.ps, r"\\\.\(db\|sqlite\|sqlite3\|pfx\|p12\|key\)\$")
        self.assertIn('Private or unexpected file:', self.ps)
        self.assertIn('Archive contains user data', self.ps)

    def test_hash_manifest_and_no_overwrite(self):
        self.assertIn('SHA256SUMS.txt', self.ps)
        self.assertIn('Get-FileHash', self.ps)
        self.assertIn('Output already exists:', self.ps)

    def test_no_windows_runtime_in_debian(self):
        self.assertIn("if ($env:OS -ne 'Windows_NT')", self.ps)


if __name__ == '__main__':
    unittest.main()
