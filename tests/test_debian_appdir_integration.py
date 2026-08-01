from pathlib import Path
import subprocess
import tempfile
import unittest


class DebianAppDirIntegrationTests(
    unittest.TestCase
):
    def test_real_deb_contains_same_runtime_model(
        self,
    ):
        deb = Path(
            "dist/Inwestor_4_4.0_RC1_amd64.deb"
        )

        if not deb.is_file():
            self.skipTest(
                "Brak zbudowanego .deb."
            )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(
                [
                    "dpkg-deb",
                    "-x",
                    str(deb),
                    str(root),
                ],
                check=True,
            )

            required = (
                root
                / "opt/inwestor/AppDir/AppRun",
                root
                / "opt/inwestor/AppDir/"
                "usr/bin/python3",
                root
                / "opt/inwestor/AppDir/"
                "usr/lib/libtk8.6.so",
                root
                / "opt/inwestor/AppDir/"
                "usr/lib/libtcl8.6.so",
                root
                / "opt/inwestor/AppDir/"
                "usr/lib/inwestor/"
                "native_tk_runtime.json",
                root / "usr/bin/inwestor",
            )

            for path in required:
                self.assertTrue(
                    path.is_file(),
                    msg=str(path),
                )

            launcher = (
                root / "usr/bin/inwestor"
            ).read_text(
                encoding="utf-8"
            )
            self.assertIn(
                "/opt/inwestor/AppDir/AppRun",
                launcher,
            )


if __name__ == "__main__":
    unittest.main()
