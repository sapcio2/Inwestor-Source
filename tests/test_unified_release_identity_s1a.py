from pathlib import Path
import json, unittest
class S1a(unittest.TestCase):
    def test_identity(self):
        self.assertIn('VERSION = "5.0 RC1"',Path("app/config.py").read_text())
        self.assertIn('APP_VERSION = "5.0 RC1"',Path("app/core/version.py").read_text())
        self.assertIn('API_VERSION = "5.0 RC1"',Path("app/backend/openapi_metadata.py").read_text())
        self.assertEqual(json.loads(Path("config.json").read_text())["version"],"5.0 RC1")
    def test_frontend(self):
        self.assertIn('version: "5.0 RC1"',Path("app/frontend/app.js").read_text())
        self.assertIn('id="frontend-version">5.0 RC1<',Path("app/frontend/index.html").read_text())
    def test_artifacts(self):
        self.assertIn("Inwestor_5_Release",Path("app/services/release_builder.py").read_text())
        self.assertIn("Inwestor_5.AppDir",Path("app/services/appdir_builder.py").read_text())
        self.assertIn("Inwestor_5_",Path("app/services/appimage_builder.py").read_text())
        self.assertIn("Inwestor_5_",Path("app/services/debian_package_builder.py").read_text())
    def test_manifest(self):
        self.assertEqual(json.loads(Path("deployment/release_manifest.json").read_text())["application"],"Inwestor 5.0")
    def test_historical_migrations_untouched(self):
        self.assertIn("Inwestor 4.0:",Path("app/database/migrations.py").read_text())
    def test_schema_untouched(self):
        self.assertEqual(json.loads(Path("config.json").read_text())["schema_version"],310)
        self.assertIn("TARGET_SCHEMA_VERSION = 408",Path("app/database/migrations.py").read_text())
    def test_visible_legacy_titles_removed(self):
        self.assertNotIn("Inwestor 2.2 — pierwsze uruchomienie",Path("app/ui/first_run_wizard.py").read_text())
        self.assertNotIn("Diagnostyka Inwestora 1.4.1",Path("app/ui/main_window.py").read_text())
if __name__=="__main__": unittest.main()
