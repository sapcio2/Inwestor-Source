from pathlib import Path
import re
import unittest


class FairValueAuditNoLegacyWarningBlockFix2Tests(unittest.TestCase):
    def test_no_warning_map_after_audit_call(self):
        text = Path("app/frontend/market_intelligence.js").read_text(
            encoding="utf-8"
        )
        call = text.index("fairValueAuditCardsRC181j(p, models)")
        tail = text[call:call + 7000]

        forbidden = [
            r'\$\{\s*warnings\.map\(',
            r'\$\{\s*\(warnings\s*\|\|\s*\[\]\)\.map\(',
            r'\$\{\s*\(p\?\.warnings\s*\|\|\s*\[\]\)\.map\(',
            r'\$\{\s*p\?\.warnings\?\.map\(',
        ]
        for pattern in forbidden:
            self.assertIsNone(re.search(pattern, tail))

    def test_technical_details_still_render_warning_list(self):
        text = Path("app/frontend/market_intelligence.js").read_text(
            encoding="utf-8"
        )
        helper_start = text.index("function fairValueAuditCardsRC181j(")
        helper_end = text.index("export class MarketIntelligenceView", helper_start)
        helper = text[helper_start:helper_end]

        self.assertIn("Szczegóły techniczne", helper)
        self.assertIn("warnings.map", helper)


if __name__ == "__main__":
    unittest.main()
