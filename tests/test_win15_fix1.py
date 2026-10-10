from __future__ import annotations
import ast
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "deployment/windows/Inwestor.spec"
BUILD = ROOT / "deployment/windows/build_windows.ps1"


class WindowsPackagingFix1Tests(unittest.TestCase):
    def test_spec_repository_root_is_correct(self):
        tree = ast.parse(SPEC.read_text(encoding="utf-8"))
        assignment = next(
            n for n in tree.body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "root" for t in n.targets)
        )
        with tempfile.TemporaryDirectory() as temp:
            fake_root = Path(temp)
            specdir = fake_root / "deployment" / "windows"
            specdir.mkdir(parents=True)
            actual = eval(compile(ast.Expression(assignment.value), "<spec-root>", "eval"),
                          {"Path": Path, "SPECPATH": str(specdir)})
            self.assertEqual(actual, fake_root.resolve())

    def test_spec_fails_fast_for_wrong_root(self):
        source = SPEC.read_text(encoding="utf-8")
        self.assertIn("Invalid repository root for spec", source)
        self.assertIn("windows_portable_launcher.py", source)

    def test_frozen_frontend_collected_at_expected_location(self):
        source = SPEC.read_text(encoding="utf-8")
        self.assertIn("'app/frontend'", source)
        self.assertIn("COLLECT(", source)

    def test_build_checks_executable_and_frontend(self):
        source = BUILD.read_text(encoding="utf-8")
        self.assertIn("Inwestor.exe", source)
        self.assertIn("_internal\\app\\frontend\\index.html", source)
        self.assertIn("Test-Path -LiteralPath", source)

    def test_build_remains_windows_only(self):
        source = BUILD.read_text(encoding="utf-8")
        self.assertIn("Windows_NT", source)
        self.assertIn("PyInstaller", source)


if __name__ == "__main__":
    unittest.main()
