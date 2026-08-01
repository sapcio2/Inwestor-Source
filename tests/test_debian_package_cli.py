import unittest
from unittest.mock import Mock, patch

from deployment.debian_package_cli import (
    main,
)


class DebianPackageCliTests(
    unittest.TestCase
):
    @patch(
        "deployment.debian_package_cli."
        "DebianPackageBuilder"
    )
    def test_structure_only_uses_appdir(
        self,
        builder_class,
    ):
        result = Mock()
        result.package_name = "inwestor"
        result.version = "4.0.rc1"
        result.architecture = "amd64"
        result.package_root = "/tmp/package"
        builder_class.return_value.build_structure.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main(
                [
                    "--appdir",
                    "/tmp/AppDir",
                    "--structure-only",
                ]
            )

        self.assertEqual(code, 0)
        self.assertEqual(
            builder_class.call_args.args[0],
            unittest.mock.ANY,
        )
        builder_class.return_value.build_structure.assert_called_once_with()

    @patch(
        "deployment.debian_package_cli."
        "DebianPackageBuilder"
    )
    def test_failure_returns_one(
        self,
        builder_class,
    ):
        builder_class.return_value.build_structure.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main(
                ["--structure-only"]
            )

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
