import unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
JS=(R/"app/frontend/composite_decision_details.js").read_text(encoding="utf-8")
CSS=(R/"app/frontend/styles.css").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_helpers(self):
        for x in ("dailyActionWorkflowAttentionSummary","dailyActionWorkflowAttentionHeadline","renderDailyActionWorkflowAttentionSummary"):
            self.assertIn(x,JS)
    def test_buckets(self):
        for x in ("planned","missingMarketPrice","near","close","veryClose","atTarget","attention"):
            self.assertIn(x,JS)
    def test_existing_distance_contract(self):
        self.assertIn("dailyActionWorkflowTargetDistance(item, context)",JS)
        self.assertIn("dailyActionWorkflowTargetProximity(distance)",JS)
    def test_rendered(self):
        self.assertIn("${renderDailyActionWorkflowAttentionSummary(items)}",JS)
        self.assertIn("data-daily-action-workflow-attention-summary",JS)
    def test_stats(self):
        for x in ("PLANNED","NEAR","CLOSE","VERY_CLOSE","AT_TARGET","NO_MARKET_PRICE"):
            self.assertIn(f'data-attention-stat="{x}"',JS)
    def test_styles(self):
        self.assertIn(".daily-action-workflow-attention-summary {",CSS)
        self.assertIn("data-workflow-attention-level",CSS)
if __name__=="__main__": unittest.main()
