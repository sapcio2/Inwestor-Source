import unittest
from unittest.mock import Mock, patch

from deployment.debian_package_cli import (
    main,
)


class DebianPackageBuildCliTests(
    unittest.TestCase
):
    @patch(
        "deployment.debian_package_cli."
        "DebianPackageBuilder"
    )
    def test_default_builds_deb(
        self,
        builder_class,
    ):
        result = Mock()
        result.deb_path = "/tmp/inwestor.deb"
        result.sha256_path = (
            "/tmp/inwestor.deb.sha256"
        )
        result.sha256 = "abc"
        result.archive_size_bytes = 123
        result.package.version = "4.0.rc1"
        result.package.architecture = "amd64"

        builder_class.return_value.build_deb.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)
        builder_class.return_value.build_deb.assert_called_once_with()

    @patch(
        "deployment.debian_package_cli."
        "DebianPackageBuilder"
    )
    def test_default_appdir_is_passed(
        self,
        builder_class,
    ):
        result = Mock()
        result.deb_path = "/tmp/inwestor.deb"
        result.sha256_path = (
            "/tmp/inwestor.deb.sha256"
        )
        result.sha256 = "abc"
        result.archive_size_bytes = 123
        result.package.version = "4.0.rc1"
        result.package.architecture = "amd64"
        builder_class.return_value.build_deb.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)
        self.assertIn(
            "Inwestor_5.AppDir",
            str(
                builder_class.call_args.args[0]
            ),
        )


if __name__ == "__main__":
    unittest.main()
