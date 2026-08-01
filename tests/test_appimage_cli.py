import unittest
from unittest.mock import Mock, patch

from deployment.appimage_cli import main


class AppImageCliTests(unittest.TestCase):
    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_ready_plan_returns_zero(
        self,
        builder_class,
    ):
        plan = Mock()
        plan.version = "4.0 RC1"
        plan.architecture = "x86_64"
        plan.appdir_path = "/tmp/AppDir"
        plan.appimagetool_path = "/tmp/tool"
        plan.artifact_path = "/tmp/file.AppImage"
        plan.manifest_path = "/tmp/plan.json"
        plan.ready = True
        plan.errors = ()
        builder_class.return_value.prepare.return_value = (
            plan
        )

        with patch("builtins.print"):
            code = main(["--prepare-only"])

        self.assertEqual(code, 0)

    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_unready_plan_returns_two(
        self,
        builder_class,
    ):
        plan = Mock()
        plan.version = "4.0 RC1"
        plan.architecture = "x86_64"
        plan.appdir_path = "/tmp/AppDir"
        plan.appimagetool_path = None
        plan.artifact_path = "/tmp/file.AppImage"
        plan.manifest_path = "/tmp/plan.json"
        plan.ready = False
        plan.errors = (
            "appimagetool_not_found",
        )
        builder_class.return_value.prepare.return_value = (
            plan
        )

        with patch("builtins.print"):
            code = main(["--prepare-only"])

        self.assertEqual(code, 2)

    @patch(
        "deployment.appimage_cli.AppImageBuilder"
    )
    def test_exception_returns_one(
        self,
        builder_class,
    ):
        builder_class.return_value.prepare.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main(["--prepare-only"])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
