from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.services.native_tk_runtime import (
    NativeTkRuntimeBundler,
)


class NativeTkRuntimeTests(
    unittest.TestCase
):
    def test_core_system_libraries_are_excluded(
        self,
    ):
        excluded = (
            NativeTkRuntimeBundler
            .CORE_SYSTEM_LIBRARIES
        )
        self.assertIn(
            "libc.so.6",
            excluded,
        )
        self.assertIn(
            "libm.so.6",
            excluded,
        )

    def test_ldd_parser_reads_mapped_library(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = Path(tmp) / "AppDir"
            appdir.mkdir()
            bundler = NativeTkRuntimeBundler(
                appdir
            )

            output = (
                "\tlibtk8.6.so => "
                "/usr/lib/libtk8.6.so "
                "(0x00000000)\n"
            )

            with patch(
                "subprocess.run"
            ) as run:
                run.return_value.returncode = 0
                run.return_value.stdout = output
                run.return_value.stderr = ""

                result = bundler._ldd(
                    Path("/tmp/_tkinter.so")
                )

            self.assertEqual(
                result["libtk8.6.so"],
                Path(
                    "/usr/lib/libtk8.6.so"
                ),
            )

    def test_missing_appdir_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(
                FileNotFoundError
            ):
                NativeTkRuntimeBundler(
                    Path(tmp) / "missing"
                ).bundle()


if __name__ == "__main__":
    unittest.main()
