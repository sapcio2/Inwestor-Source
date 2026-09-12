from __future__ import annotations

import sqlite3
import unittest

from app.services.report_metric_overrides import (
    apply_report_metric_overrides,
    get_report_metric_overrides,
    save_report_metric_override,
)
from app.services.report_center import _financial_statement_summary


class ReportMetricOverrideTests(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.row_factory = sqlite3.Row
        self.c.execute(
            """
            CREATE TABLE financial_statements (
                id INTEGER PRIMARY KEY,
                market TEXT,
                ticker TEXT,
                period_end TEXT,
                period_type TEXT,
                fiscal_year INTEGER,
                fiscal_quarter INTEGER,
                currency TEXT,
                revenue REAL,
                ebitda REAL,
                ebit REAL,
                net_income REAL,
                eps REAL,
                operating_cash_flow REAL,
                free_cash_flow REAL,
                source TEXT,
                reported_at TEXT
            )
            """
        )
        rows = [
            (1,"GPW","TPE","2025-06-30","QUARTERLY",2025,2,"PLN",7667,1880,1224,923,.53,1136,0,"YAHOO_FINANCE","2025-06-30"),
            (2,"GPW","TPE","2026-03-31","QUARTERLY",2026,1,"PLN",9507,2071,1401,979,.56,2108,1047,"YAHOO_FINANCE","2026-03-31"),
            (3,"GPW","TPE","2026-06-30","QUARTERLY",2026,2,"PLN",7755,1665,984,586,.33,2659,1460,"YAHOO_FINANCE","2026-06-30"),
        ]
        self.c.executemany(
            "INSERT INTO financial_statements VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            rows,
        )

    def tearDown(self):
        self.c.close()

    def save(self, metric, value):
        return save_report_metric_override(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
            period_end="2026-06-30",
            metric=metric,
            value=value,
            currency="PLN",
            source="BANKIER_PAP_FINAL",
            source_url="https://example.invalid/final",
            source_published_at="2026-09-09T18:02:00",
        )

    def test_override_storage_is_separate_from_financial_statements(self):
        self.save("ebitda", 1606)
        original = self.c.execute(
            "SELECT ebitda,source FROM financial_statements WHERE id=3"
        ).fetchone()
        self.assertEqual(original["ebitda"], 1665)
        self.assertEqual(original["source"], "YAHOO_FINANCE")

        overrides = get_report_metric_overrides(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
            period_end="2026-06-30",
        )
        self.assertEqual(overrides["values"]["ebitda"], 1606)

    def test_summary_uses_official_metrics_before_comparison_and_assessment(self):
        self.save("revenue", 7755)
        self.save("ebitda", 1606)
        self.save("ebit", 915)
        self.save("net_income", 586)

        result = _financial_statement_summary(
            self.c,
            ticker="TPE",
            event_date="2026-09-09",
        )
        self.assertEqual(result["ebitda"], 1606)
        self.assertEqual(result["ebit"], 915)
        self.assertEqual(result["net_income"], 586)
        self.assertEqual(result["base_source"], "YAHOO_FINANCE")
        self.assertTrue(result["has_official_metric_overrides"])
        self.assertEqual(result["official_metric_override_count"], 4)

        expected_yoy = (1606 - 1880) / 1880 * 100.0
        self.assertAlmostEqual(
            result["comparison"]["metrics"]["ebitda"]["yoy_pct"],
            expected_yoy,
        )
        self.assertIsNotNone(result["assessment"]["score"])

    def test_apply_override_marks_provenance(self):
        base = {"source": "YAHOO_FINANCE", "ebitda": 1665}
        overrides = {
            "values": {"ebitda": 1606},
            "items": [{"metric": "ebitda", "value": 1606, "source": "BANKIER_PAP_FINAL"}],
        }
        result = apply_report_metric_overrides(base, overrides)
        self.assertEqual(result["ebitda"], 1606)
        self.assertEqual(result["base_source"], "YAHOO_FINANCE")
        self.assertEqual(
            result["data_provenance"],
            "OFFICIAL_OVERRIDE_WITH_PROVIDER_FALLBACK",
        )

    def test_unsupported_metric_is_rejected(self):
        with self.assertRaises(ValueError):
            self.save("invented_metric", 123)


if __name__ == "__main__":
    unittest.main()
