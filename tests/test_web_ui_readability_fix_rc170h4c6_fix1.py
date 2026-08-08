from pathlib import Path
import unittest


class WebUIReadabilityFixRC170h4c6Fix1Tests(unittest.TestCase):
    def setUp(self):
        self.css = Path("app/frontend/styles.css").read_text()

    def test_shared_dark_theme_tokens_exist(self):
        for token in (
            "--surface: #141f3a",
            "--surface-muted: #111a31",
            "--panel: #141f3a",
            "--border: #2b3a62",
            "--muted: #aab6d3",
            "--text: #f4f7fb",
        ):
            self.assertIn(token, self.css)

    def test_dynamic_messages_are_dark_and_readable(self):
        self.assertIn(".operation-message {", self.css)
        self.assertIn(".operation-issues {", self.css)
        self.assertIn(".financial-statements-import-status {", self.css)
        self.assertIn("background: var(--surface-muted)", self.css)
        self.assertIn("color: var(--text)", self.css)

    def test_market_intelligence_items_use_dark_surface(self):
        self.assertIn(".mi-universe-item,", self.css)
        self.assertIn("background: var(--surface-muted)", self.css)


if __name__ == "__main__":
    unittest.main()
