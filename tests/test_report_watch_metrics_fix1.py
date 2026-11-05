from __future__ import annotations

import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "app/backend/scheduled_automation.py"

class ReportWatchMetricsFix1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = TARGET.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.fn = next(
            node for node in ast.walk(cls.tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == "_run_report_watch"
        )
        cls.segment = ast.get_source_segment(cls.source, cls.fn) or ""

    def test_report_watch_keeps_publication_detection(self):
        self.assertIn("detect_gpw_report_publications", self.segment)

    def test_report_watch_refreshes_official_metrics(self):
        self.assertIn("refresh_gpw_official_report_metrics", self.segment)
        self.assertIn("lookback_days=21", self.segment)

    def test_metrics_refresh_is_guarded_by_new_detection(self):
        self.assertIn('publication_result.get("detected", 0)', self.segment)
        self.assertIn("retry_due = _gpw_metrics_retry_due(", self.segment)
        self.assertIn("should_refresh_metrics = detected > 0 or retry_due", self.segment)
        self.assertIn("if not should_refresh_metrics:", self.segment)

    def test_report_watch_returns_metrics_observability(self):
        self.assertIn('result["official_report_metrics_update"] = metrics_result', self.segment)

    def test_metrics_failure_does_not_discard_publication_result(self):
        self.assertIn('"status": "partial"', self.segment)
        self.assertIn('"errors": [str(exc)]', self.segment)

if __name__ == "__main__":
    unittest.main()
