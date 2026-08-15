from pathlib import Path
import unittest


class CalendarContractAlignmentRC1140cFix71cTests(unittest.TestCase):
    def test_scope_regression_expects_user_filtered_events(self):
        text = Path("tests/test_dashboard_scope_fix71_regression.py").read_text(encoding="utf-8")
        self.assertIn(
            'self.assertEqual(result["events"], [{"ticker": "PZU", "title": "Raport"}])',
            text,
        )

    def test_admin_restore_contract_still_exists(self):
        text = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn('if role == "ADMIN":', text)
        self.assertIn('scoped["events"] = snapshot.get("events") or []', text)


if __name__ == "__main__":
    unittest.main()
