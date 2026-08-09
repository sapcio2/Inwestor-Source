from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_new_audit_remains(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        self.assertIn("fairValueAuditCardsRC181j(p, models)",js)
        self.assertIn("Szczegóły techniczne",js)
        self.assertIn("proposal?.warnings",js)

    def test_common_legacy_forms_absent(self):
        js=Path("app/frontend/market_intelligence.js").read_text(encoding="utf-8")
        forbidden=[
            '${warnings.map(w=>`<p class="negative">${esc(w)}</p>`).join("")}',
            '${(warnings||[]).map(w=>`<p class="negative">${esc(w)}</p>`).join("")}',
            '${(p?.warnings||[]).map(w=>`<p class="negative">${esc(w)}</p>`).join("")}',
        ]
        for token in forbidden:
            self.assertNotIn(token,js)
