import unittest
from unittest.mock import Mock, patch

from deployment.native_tk_runtime_cli import (
    main,
)


class NativeTkRuntimeCliTests(
    unittest.TestCase
):
    @patch(
        "deployment.native_tk_runtime_cli."
        "NativeTkRuntimeBundler"
    )
    def test_bundle_returns_zero(
        self,
        bundler_class,
    ):
        result = Mock()
        result.appdir_path = "/tmp/AppDir"
        result.tkinter_extension = "/tmp/_tkinter.so"
        result.libraries = ()
        result.tcl_library = "/tmp/tcl"
        result.tk_library = "/tmp/tk"
        result.metadata_path = "/tmp/info.json"
        bundler_class.return_value.bundle.return_value = (
            result
        )

        with patch("builtins.print"):
            code = main([])

        self.assertEqual(code, 0)

    @patch(
        "deployment.native_tk_runtime_cli."
        "NativeTkRuntimeBundler"
    )
    def test_failure_returns_one(
        self,
        bundler_class,
    ):
        bundler_class.return_value.bundle.side_effect = (
            RuntimeError("broken")
        )

        with patch("sys.stderr"):
            code = main([])

        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
