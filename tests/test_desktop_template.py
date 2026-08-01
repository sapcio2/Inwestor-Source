from pathlib import Path
import unittest


class DesktopTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.template = Path(
            "desktop/inwestor.desktop.in"
        ).read_text(encoding="utf-8")

    def test_uses_current_placeholders(self):
        self.assertIn("@NAME@", self.template)
        self.assertIn("@EXEC@", self.template)
        self.assertIn("@ICON@", self.template)

    def test_old_install_dir_placeholder_is_removed(self):
        self.assertNotIn(
            "{INSTALL_DIR}",
            self.template,
        )

    def test_old_version_name_is_removed(self):
        self.assertNotIn(
            "Inwestor 3.10.0",
            self.template,
        )


if __name__ == "__main__":
    unittest.main()
