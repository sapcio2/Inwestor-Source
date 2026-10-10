import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'deployment/windows/package_win17a.ps1'
VERIFY = ROOT / 'deployment/windows/verify_win17a.ps1'

class Win17aContractTests(unittest.TestCase):
    def test_packager_windows_only(self):
        s = PACKAGE.read_text(encoding='utf-8')
        self.assertIn("$env:OS -ne 'Windows_NT'", s)
        self.assertIn('dist\\Inwestor', s)
        self.assertIn('Inwestor.exe', s)
        self.assertIn('_internal\\app\\frontend\\index.html', s)

    def test_no_source_or_private_data_export(self):
        s = PACKAGE.read_text(encoding='utf-8')
        self.assertIn('LOCALAPPDATA', s)
        self.assertIn('ReparsePoint', s)
        self.assertIn('Potential private file', s)
        self.assertIn('Output exists:', s)
        self.assertNotIn('Copy-Item -LiteralPath $root', s)

    def test_manifest_and_zip(self):
        s = PACKAGE.read_text(encoding='utf-8')
        self.assertIn('SHA256SUMS.txt', s)
        self.assertIn('CreateFromDirectory', s)
        self.assertIn('Get-FileHash', s)
        self.assertIn('finally', s)

    def test_verifier_checks_every_file(self):
        s = VERIFY.read_text(encoding='utf-8')
        self.assertIn('Checksum mismatch', s)
        self.assertIn('Unexpected or missing files', s)
        self.assertIn('WIN1.7a VERIFY OK', s)

if __name__ == '__main__':
    unittest.main()
