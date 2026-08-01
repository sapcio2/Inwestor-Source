from pathlib import Path
import json
import os
import subprocess
import unittest


class EmbeddedPythonRuntimeTests(unittest.TestCase):
    def test_built_appdir_uses_embedded_stdlib(self):
        appdir = Path("dist/Inwestor_4.AppDir").resolve()

        if not appdir.is_dir():
            self.skipTest("Brak zbudowanego AppDir.")

        metadata = (
            appdir
            / "usr/lib/inwestor/embedded_python_info.json"
        )
        self.assertTrue(metadata.is_file())

        data = json.loads(
            metadata.read_text(encoding="utf-8")
        )
        short = ".".join(
            data["python_version"].split(".")[:2]
        )
        stdlib = (
            appdir / "usr/lib" / f"python{short}"
        )
        site = next(
            (
                appdir / "usr/lib/inwestor"
            ).glob("python*/site-packages")
        )
        app_root = (
            appdir / "usr/lib/inwestor/application"
        )
        python = appdir / "usr/bin/python3"

        env = os.environ.copy()
        env["PYTHONHOME"] = str(appdir / "usr")
        env["PYTHONNOUSERSITE"] = "1"
        env["PYTHONPATH"] = f"{site}:{app_root}"
        env["LD_LIBRARY_PATH"] = (
            f"{appdir / 'usr/lib'}:"
            f"{env.get('LD_LIBRARY_PATH', '')}"
        )

        completed = subprocess.run(
            [
                str(python),
                "-c",
                (
                    "import json, sqlite3, tkinter, sys; "
                    "print(json.__file__); "
                    "print('\\n'.join(sys.path))"
                ),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
            cwd=app_root,
        )

        self.assertEqual(
            completed.returncode,
            0,
            msg=completed.stderr,
        )
        self.assertIn(str(stdlib), completed.stdout)
        output_paths = [
            line.strip()
            for line in completed.stdout.splitlines()
            if line.strip()
        ]

        self.assertFalse(
            any(
                line.startswith(
                    f"/usr/lib/python{short}"
                )
                for line in output_paths
            ),
            msg=output_paths,
        )
        self.assertFalse(
            any(
                line.startswith(
                    f"/usr/local/lib/python{short}"
                )
                for line in output_paths
            ),
            msg=output_paths,
        )


if __name__ == "__main__":
    unittest.main()
