from __future__ import annotations
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WIN = ROOT / "deployment" / "windows"

class Win16Fix1Tests(unittest.TestCase):
    def test_installs_both_requirements(self):
        src = (WIN / "setup_win16.ps1").read_text(encoding="utf-8")
        self.assertIn("'requirements.txt'", src)
        self.assertIn("'requirements-backend.txt'", src)
        self.assertIn("pip install -r $requirements", src)
    def test_checks_critical_imports(self):
        src = (WIN / "setup_win16.ps1").read_text(encoding="utf-8")
        self.assertIn("import fastapi, uvicorn, httpx, pandas, yfinance", src)
        self.assertIn("Required Windows dependencies cannot be imported", src)
    def test_export_blocks_private_file_names(self):
        src = (WIN / "prepare_win16_export.sh").read_text(encoding="utf-8")
        self.assertIn('".env"', src)
        self.assertIn('".sqlite3"', src)
        self.assertIn('".pem"', src)
        self.assertIn('".venv"', src)
    def test_export_has_integrity_checks(self):
        src = (WIN / "prepare_win16_export.sh").read_text(encoding="utf-8")
        self.assertIn("WIN16_SHA256SUMS.txt", src)
        self.assertIn("testzip()", src)
    def test_does_not_change_windows_launcher(self):
        self.assertTrue((ROOT / "app/windows_portable_launcher.py").is_file())

if __name__ == "__main__":
    unittest.main()
