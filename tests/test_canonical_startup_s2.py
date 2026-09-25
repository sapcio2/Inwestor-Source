from __future__ import annotations

from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import app.startup_launcher as launcher


class S2CanonicalStartupTests(unittest.TestCase):
    def test_reuses_existing_healthy_backend(self):
        with patch.object(launcher, "_backend_is_healthy", return_value=True), patch(
            "sys.stdout", new_callable=StringIO
        ) as output:
            process, handle = launcher._start_backend()

        self.assertIsNone(process)
        self.assertIsNone(handle)
        self.assertIn("już działa", output.getvalue())

    def test_starts_lan_backend_with_same_python(self):
        process = Mock()
        process.poll.return_value = None

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            launcher, "_backend_is_healthy", side_effect=[False, True]
        ), patch.object(
            launcher, "_backend_log_path", return_value=Path(tmp) / "backend.log"
        ), patch.object(
            launcher.subprocess, "Popen", return_value=process
        ) as popen:
            started, handle = launcher._start_backend()
            handle.close()

        self.assertIs(started, process)
        command = popen.call_args.args[0]
        self.assertEqual(command[0], launcher.sys.executable)
        self.assertEqual(
            command[1:],
            [
                "-m",
                "deployment.backend_cli",
                "--lan",
                "--port",
                "8000",
            ],
        )

    def test_main_runs_desktop_after_backend_ready(self):
        process = Mock()
        process.poll.return_value = 0
        handle = Mock()
        handle.closed = True

        with patch.object(launcher, "ensure_user_directories"), patch.object(
            launcher, "ensure_first_admin", return_value=True
        ), patch.object(
            launcher, "_start_backend", return_value=(process, handle)
        ), patch.object(
            launcher, "register_builtin_plugins"
        ) as plugins, patch.object(
            launcher, "run_app"
        ) as desktop, patch.object(
            launcher, "_stop_backend"
        ) as stop:
            code = launcher.main()

        self.assertEqual(code, 0)
        plugins.assert_called_once_with()
        desktop.assert_called_once_with()
        stop.assert_called()

    def test_main_does_not_open_browser(self):
        source = Path("app/startup_launcher.py").read_text(encoding="utf-8")
        for token in ("webbrowser", "xdg-open", "firefox", "chromium"):
            self.assertNotIn(token, source)


class S2LauncherContractTests(unittest.TestCase):
    def test_development_and_release_launchers_use_supervisor(self):
        for rel in ("start.sh", "start_release.sh"):
            text = Path(rel).read_text(encoding="utf-8")
            self.assertIn("-m app.startup_launcher", text)
            self.assertNotIn("python main.py", text)

    def test_release_manifest_contains_backend_cli(self):
        text = Path("deployment/release_manifest.json").read_text(encoding="utf-8")
        self.assertIn('"deployment/backend_cli.py"', text)

    def test_appdir_internal_launcher_uses_supervisor(self):
        source = Path("app/services/appdir_builder.py").read_text(encoding="utf-8")
        self.assertIn("-m app.startup_launcher", source)


if __name__ == "__main__":
    unittest.main()
