from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class XTBImportWebFoundationTests(unittest.TestCase):
    def test_frontend_contains_xtb_import_view(self):
        html = (ROOT / "app/frontend/index.html").read_text()
        self.assertIn('id="xtb-import-view"', html)
        self.assertIn("RC1.5.0a", html)
        self.assertIn('id="xtb-file-input"', html)
        self.assertIn('id="xtb-import-button"', html)

    def test_frontend_integrates_xtb_module(self):
        app = (ROOT / "app/frontend/app.js").read_text()
        api = (ROOT / "app/frontend/api.js").read_text()
        module = (ROOT / "app/frontend/xtb_import.js").read_text()
        self.assertIn("XTBImportView", app)
        self.assertIn("previewXTBImport", api)
        self.assertIn("importXTBFile", api)
        self.assertIn("class XTBImportView", module)
        self.assertIn("file.arrayBuffer()", api)

    def test_responsive_styles_are_present(self):
        css = (ROOT / "app/frontend/styles.css").read_text()
        self.assertIn(".xtb-import-layout", css)
        self.assertIn(".xtb-drop-zone", css)
        self.assertIn("@media (max-width: 900px)", css)
