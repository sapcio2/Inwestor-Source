from pathlib import Path
import json
import os
import subprocess
import unittest


class NativeTkRuntimeIntegrationTests(
    unittest.TestCase
):
    def test_built_appdir_imports_tkinter_with_bundled_libraries(
        self,
    ):
        appdir = Path(
            "dist/Inwestor_4.AppDir"
        ).resolve()

        if not appdir.is_dir():
            self.skipTest(
                "Brak zbudowanego AppDir."
            )

        metadata_path = (
            appdir
            / "usr/lib/inwestor/"
            "native_tk_runtime.json"
        )
        self.assertTrue(
            metadata_path.is_file()
        )

        metadata = json.loads(
            metadata_path.read_text(
                encoding="utf-8"
            )
        )
        names = {
            item["name"]
            for item in metadata["libraries"]
        }

        self.assertTrue(
            any(
                name.startswith("libtk")
                for name in names
            )
        )
        self.assertTrue(
            any(
                name.startswith("libtcl")
                for name in names
            )
        )

        python = appdir / "usr/bin/python3"
        site = next(
            (
                appdir / "usr/lib/inwestor"
            ).glob("python*/site-packages")
        )
        application = (
            appdir
            / "usr/lib/inwestor/application"
        )

        env = os.environ.copy()
        env["PYTHONHOME"] = str(
            appdir / "usr"
        )
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = (
            f"{site}:{application}"
        )
        env["LD_LIBRARY_PATH"] = str(
            appdir / "usr/lib"
        )
        env["TCL_LIBRARY"] = metadata[
            "tcl_library"
        ]
        env["TK_LIBRARY"] = metadata[
            "tk_library"
        ]

        completed = subprocess.run(
            [
                str(python),
                "-c",
                (
                    "import _tkinter, tkinter; "
                    "t=tkinter.Tcl(); "
                    "print(_tkinter.TK_VERSION); "
                    "print(t.eval('info library'))"
                ),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
            env=env,
            cwd=application,
        )

        self.assertEqual(
            completed.returncode,
            0,
            msg=completed.stderr,
        )
        self.assertIn(
            str(appdir),
            completed.stdout,
        )


if __name__ == "__main__":
    unittest.main()
