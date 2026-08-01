from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from app.services.installer_service import (
    InstallAction,
    InstallerService,
)


class InstallerCoreTests(unittest.TestCase):
    def _release(
        self,
        root: Path,
        *,
        marker: str = "new",
    ) -> Path:
        release = root / "release"
        (release / "app").mkdir(
            parents=True
        )
        (
            release
            / "app"
            / "marker.txt"
        ).write_text(
            marker,
            encoding="utf-8",
        )
        (release / "main.py").write_text(
            "print('ok')\n",
            encoding="utf-8",
        )
        (
            release
            / "requirements.txt"
        ).write_text(
            "",
            encoding="utf-8",
        )
        (
            release
            / "start_release.sh"
        ).write_text(
            "#!/bin/sh\n",
            encoding="utf-8",
        )
        (
            release
            / "release_info.json"
        ).write_text(
            json.dumps(
                {
                    "format": "inwestor-release",
                    "format_version": 1,
                    "version": "4.0 TEST",
                }
            ),
            encoding="utf-8",
        )
        return release

    def _service(
        self,
        root: Path,
        release: Path,
    ) -> InstallerService:
        return InstallerService(
            release,
            home=root / "home",
            application_dir=root / "installed",
        )

    def _fake_runtime(
        self,
        staged: Path,
    ) -> None:
        python = (
            staged
            / ".venv/bin/python"
        )
        python.parent.mkdir(
            parents=True
        )
        python.write_text(
            "#!/bin/sh\n",
            encoding="utf-8",
        )

    def test_install_copies_release_transactionally(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = self._release(root)
            service = self._service(
                root,
                release,
            )

            with patch.object(
                service,
                "_prepare_runtime",
                side_effect=self._fake_runtime,
            ):
                result = service.install(
                    InstallAction.INSTALL
                )

            self.assertTrue(result.validation.ok)
            self.assertEqual(
                (
                    root
                    / "installed/app/marker.txt"
                ).read_text(
                    encoding="utf-8"
                ),
                "new",
            )

    def test_install_rejects_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = self._release(root)
            destination = root / "installed"
            destination.mkdir()

            service = self._service(
                root,
                release,
            )

            with self.assertRaises(
                FileExistsError
            ):
                service.install(
                    InstallAction.INSTALL,
                    install_dependencies=False,
                )

    def test_upgrade_replaces_program_and_keeps_user_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = self._release(
                root,
                marker="new",
            )
            destination = root / "installed"
            (destination / "app").mkdir(
                parents=True
            )
            (
                destination
                / "app/marker.txt"
            ).write_text(
                "old",
                encoding="utf-8",
            )
            user_data = (
                root
                / "home/.local/share/inwestor"
            )
            user_data.mkdir(
                parents=True
            )
            (
                user_data
                / "keep.txt"
            ).write_text(
                "keep",
                encoding="utf-8",
            )

            service = self._service(
                root,
                release,
            )

            with patch.object(
                service,
                "_prepare_runtime",
                side_effect=self._fake_runtime,
            ):
                result = service.install(
                    InstallAction.UPGRADE
                )

            self.assertTrue(result.validation.ok)
            self.assertEqual(
                (
                    destination
                    / "app/marker.txt"
                ).read_text(
                    encoding="utf-8"
                ),
                "new",
            )
            self.assertEqual(
                (
                    user_data
                    / "keep.txt"
                ).read_text(
                    encoding="utf-8"
                ),
                "keep",
            )

    def test_failed_swap_rolls_back_previous_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = self._release(root)
            destination = root / "installed"
            (destination / "app").mkdir(
                parents=True
            )
            (
                destination
                / "app/marker.txt"
            ).write_text(
                "old",
                encoding="utf-8",
            )

            service = self._service(
                root,
                release,
            )

            original_replace = Path.replace
            calls = {"count": 0}

            def failing_replace(path, target):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError(
                        "forced swap failure"
                    )
                return original_replace(
                    path,
                    target,
                )

            with patch.object(
                service,
                "_prepare_runtime",
                side_effect=self._fake_runtime,
            ):
                with patch.object(
                    Path,
                    "replace",
                    failing_replace,
                ):
                    with self.assertRaisesRegex(
                        OSError,
                        "forced swap failure",
                    ):
                        service.install(
                            InstallAction.UPGRADE
                        )

            self.assertEqual(
                (
                    destination
                    / "app/marker.txt"
                ).read_text(
                    encoding="utf-8"
                ),
                "old",
            )

    def test_validate_does_not_change_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = self._release(root)
            destination = root / "installed"
            destination.mkdir()

            service = self._service(
                root,
                release,
            )
            result = service.install(
                InstallAction.VALIDATE,
                install_dependencies=False,
            )

            self.assertFalse(result.changed)
            self.assertFalse(
                result.validation.ok
            )

    def test_invalid_release_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release = root / "release"
            release.mkdir()
            service = self._service(
                root,
                release,
            )

            with self.assertRaises(
                FileNotFoundError
            ):
                service.install(
                    InstallAction.INSTALL,
                    install_dependencies=False,
                )


if __name__ == "__main__":
    unittest.main()
