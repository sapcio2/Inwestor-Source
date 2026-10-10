from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "deployment" / "windows"


class Win16ContractTests(unittest.TestCase):
    def test_source_export_uses_git_ls_files(self):
        text = (DIR / "prepare_win16_export.sh").read_text()
        self.assertIn("git\",\"ls-files", text)
        self.assertIn("Inwestor_WIN16_Source.zip", text)

    def test_windows_bootstrap_does_not_silently_install_python(self):
        text = (DIR / "setup_win16.ps1").read_text()
        self.assertIn("python.org/downloads/windows", text)
        self.assertIn("No installation attempted", text)

    def test_build_uses_existing_win15_script(self):
        text = (DIR / "setup_win16.ps1").read_text()
        self.assertIn("build_windows.ps1", text)

    def test_smoke_checks_health_and_home(self):
        text = (DIR / "smoke_win16.ps1").read_text()
        self.assertIn("/api/v1/health", text)
        self.assertIn("http://127.0.0.1:8000/'", text)
        self.assertIn("Read-Host", text)


if __name__ == "__main__":
    unittest.main()
