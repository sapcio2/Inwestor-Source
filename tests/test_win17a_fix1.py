from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'deployment/windows/package_win17a.ps1'

class Win17aFix1Tests(unittest.TestCase):
    def test_zip_names_normalized(self):
        s = SCRIPT.read_text(encoding='utf-8')
        self.assertIn("$names = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\\','/') })", s)
        self.assertIn("'Inwestor_5_Portable/Inwestor.exe' -notin $names", s)
        self.assertIn("'Inwestor_5_Portable/_internal/app/frontend/index.html' -notin $names", s)
        self.assertIn("'Inwestor_5_Portable/SHA256SUMS.txt' -notin $names", s)

    def test_original_safety_guards(self):
        s = SCRIPT.read_text(encoding='utf-8')
        for marker in ('ReparsePoint', 'Potential private file', 'Output exists:', 'CreateFromDirectory', 'Get-FileHash'):
            self.assertIn(marker, s)
