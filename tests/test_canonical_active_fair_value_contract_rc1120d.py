from pathlib import Path
import unittest

SOURCE=Path("app/backend/market_intelligence.py").read_text(encoding="utf-8")
FV=Path("app/backend/fair_value.py").read_text(encoding="utf-8")

class CanonicalActiveFairValueContractRC1120dTests(unittest.TestCase):
    def test_uses_helper(self):
        self.assertIn("active=_canonical_active_fair_value(connection,market,ticker)",SOURCE)
    def test_filters_approved(self):
        self.assertIn("UPPER(status)='APPROVED'",SOURCE)
        self.assertIn("ORDER BY id DESC",SOURCE)
    def test_latest_proposal_still_independent(self):
        self.assertIn("SELECT proposed_fair_value,confidence_score,status,id,created_at FROM fair_value_proposals",SOURCE)
    def test_no_watchlist_insert(self):
        self.assertNotIn("INSERT INTO watchlist",FV)
        self.assertIn("UPDATE watchlist SET fair_value=",FV)
    def test_no_auto_approval(self):
        self.assertNotIn("AUTO_APPROVE",SOURCE)

if __name__=="__main__": unittest.main()
