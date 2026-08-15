from pathlib import Path
import unittest


class OrdersPartialApplyRecoveryRC1140dFix2Tests(unittest.TestCase):
    def test_partial_apply_core_changes_are_present(self):
        service = Path(
            "app/core/services/pending_order_service.py"
        ).read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")

        self.assertIn("pending_order_owners", service)
        self.assertIn("pending_order_owners", internal)
        self.assertIn("_assert_order_owner", internal)
        self.assertIn("PendingOrderNotFoundError", internal)

    def test_no_broken_identity_annotation_in_order_summary(self):
        text = Path("app/backend/routes/web_dashboard.py").read_text(encoding="utf-8")
        self.assertNotIn(
            "def _order_summary(report: dict[str, Any]) -> dict[str, Any]:\n"
            "    identity:",
            text,
        )


if __name__ == "__main__":
    unittest.main()
