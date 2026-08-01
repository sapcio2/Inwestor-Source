import unittest
from unittest.mock import Mock, patch

from deployment.debian_package_cli import main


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
        result.sha256_path = "/tmp/inwestor.deb.sha256"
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
    def test_structure_only_keeps_old_behavior(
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
            code = main(["--structure-only"])

        self.assertEqual(code, 0)
        builder_class.return_value.build_structure.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
