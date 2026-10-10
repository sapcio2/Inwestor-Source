"""Contract checks for native Windows release verifier (no Windows runtime on Debian)."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERIFIER = ROOT / 'deployment/windows/verify_win19c.ps1'
PACKAGER = ROOT / 'deployment/windows/package_win19b.ps1'

class Win19cReleaseVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps = VERIFIER.read_text(encoding='utf-8')
        cls.packager = PACKAGER.read_text(encoding='utf-8')

    def test_verifier_is_present(self):
        self.assertTrue(VERIFIER.is_file())
        self.assertIn('WIN1.9c RELEASE VERIFICATION OK', self.ps)

    def test_both_variants_and_marker(self):
        self.assertIn("@('Standard','USB')", self.ps)
        self.assertIn("$hasMarker -ne ($mode -eq 'USB')", self.ps)
        self.assertIn("$byName['portable.mode'].Length -ne 0", self.ps)

    def test_sha256_contents_not_just_manifest_presence(self):
        self.assertIn('ComputeHash($stream)', self.ps)
        self.assertIn('$actual -ne $expected[$relative]', self.ps)
        self.assertIn('$expected.Count -ne ($entries.Count - 1)', self.ps)

    def test_private_data_and_path_defenses(self):
        self.assertIn('Private file:', self.ps)
        self.assertIn('Private directory:', self.ps)
        self.assertIn('Unsafe path:', self.ps)
        self.assertIn('Duplicate archive path:', self.ps)
        self.assertIn('sqlite3', self.ps)

    def test_archive_naming_matches_packager(self):
        self.assertIn('Inwestor_5_Windows_{0}_WIN10_x64.zip', self.ps)
        self.assertIn('Inwestor_5_Windows_{0}_WIN10_x64.zip', self.packager)

    def test_native_windows_only(self):
        self.assertIn("$env:OS -ne 'Windows_NT'", self.ps)
        self.assertIn('OpenRead($archive)', self.ps)

if __name__ == '__main__':
    unittest.main()
