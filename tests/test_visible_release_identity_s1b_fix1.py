from pathlib import Path
import re
import unittest


class S1bFix1VisibleReleaseIdentityTests(unittest.TestCase):
    def test_index_has_no_visible_historical_rc_labels(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        values = re.findall(
            r'<(?:p|div)\s+class="(?:section-label|panel__kicker|eyebrow)">([^<]*)</(?:p|div)>',
            html,
            flags=re.IGNORECASE,
        )
        historical = [v for v in values if re.search(r"\bRC1\.\d", v, re.I)]
        self.assertEqual([], historical)
        self.assertIn("5.0 RC1", values)

    def test_dynamic_visible_labels_have_no_historical_rc(self):
        for rel in (
            "app/frontend/market_intelligence.js",
            "app/frontend/decision_evidence_view.js",
        ):
            text = Path(rel).read_text(encoding="utf-8")
            values = re.findall(
                r'<(?:p|div)\s+class="(?:section-label|eyebrow)">([^<]*)</(?:p|div)>',
                text,
                flags=re.IGNORECASE,
            )
            self.assertFalse(
                any(re.search(r"\bRC1\.\d", v, re.I) for v in values),
                rel,
            )

    def test_current_product_identity_stays_5_0_rc1(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn('<span id="frontend-version">5.0 RC1</span>', html)
        self.assertIn('version: "5.0 RC1"', app)

    def test_legacy_compatibility_marker_is_preserved(self):
        app = Path("app/frontend/app.js").read_text(encoding="utf-8")
        self.assertIn(
            'LEGACY_FRONTEND_VERSIONS = Object.freeze(["RC1.6.0d.1"])',
            app,
        )

    def test_historical_css_comments_remain(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        self.assertIn("/* RC1.4.0a — Portfolio Web Foundation */", css)
        self.assertIn("/* RC1.18.0c — Web Capital Plan UI */", css)


if __name__ == "__main__":
    unittest.main()
