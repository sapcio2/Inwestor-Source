from __future__ import annotations

from pathlib import Path
import unittest


class LanAccessScriptsTests(unittest.TestCase):
    def test_lan_start_script_is_explicit(self):
        text = Path("run_backend_lan.sh").read_text(encoding="utf-8")

        self.assertIn("deployment.backend_cli", text)
        self.assertIn("--lan", text)
        self.assertIn("exec python -m", text)

    def test_standard_start_script_remains_local_by_default(self):
        text = Path("run_backend.sh").read_text(encoding="utf-8")

        self.assertNotIn("--lan", text)
        self.assertIn("deployment.backend_cli", text)

    def test_documentation_contains_lan_address_and_security_scope(self):
        text = Path("docs/LAN_ACCESS.md").read_text(encoding="utf-8")

        self.assertIn("http://<IP_KOMPUTERA_Z_INWESTOREM>:8000", text)
        self.assertIn("run_backend_lan.sh", text)
        self.assertIn("sieci lokalnej", text)
        self.assertIn("Internet", text)
