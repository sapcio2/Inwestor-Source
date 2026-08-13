
from pathlib import Path
import unittest

class WebOrdersAccountSyncThemeRC1120eFix3Tests(unittest.TestCase):
    def test_catalog_uses_backend_data(self):
        api = Path("app/frontend/api.js").read_text(encoding="utf-8")
        for marker in (
            "function getOrderAccountCatalog(",
            'requestJson("/api/v1/transactions")',
            'requestJson("/api/v1/portfolio")',
            "account_number",
            "account_type",
        ):
            self.assertIn(marker, api)

    def test_no_real_numbers_hardcoded(self):
        text = (
            Path("app/frontend/api.js").read_text(encoding="utf-8")
            + Path("app/frontend/orders.js").read_text(encoding="utf-8")
            + Path("app/frontend/index.html").read_text(encoding="utf-8")
        )
        self.assertNotIn("54695441", text)
        self.assertNotIn("55103617", text)

    def test_number_select_type_readonly(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('<select id="orders-edit-account" required>', html)
        self.assertIn('id="orders-edit-account-type" readonly', html)

    def test_change_syncs_type(self):
        js = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn('addEventListener("change", () => this.syncAccountType())', js)
        self.assertIn("this.accountCatalog.find", js)
        self.assertIn("await this.loadAccountCatalog()", js)

    def test_previous_order_actions_preserved(self):
        js = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        for marker in (
            "await this.runAction(() => executeOrder(item.id))",
            "await this.runAction(() => cancelOrder(item.id))",
            "await this.runAction(() => deleteOrder(item.id))",
            "order-status-${status.toLowerCase()}",
        ):
            self.assertIn(marker, js)

    def test_dark_theme_explicit(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for marker in (
            ".orders-editor-card",
            "background: #121a30 !important",
            "color: #eef3ff !important",
            ".orders-editor-grid input[readonly]",
        ):
            self.assertIn(marker, css)

if __name__ == "__main__":
    unittest.main()
