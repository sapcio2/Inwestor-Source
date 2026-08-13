
from pathlib import Path
import unittest

class WebOrdersCloseButtonRC1120eFix4Tests(unittest.TestCase):
    def test_close_button_is_in_header(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        self.assertIn('class="modal-header orders-editor-header"', html)
        self.assertIn('id="orders-editor-close" class="icon-button orders-editor-close"', html)
        self.assertIn('title="Zamknij">&times;</button>', html)

    def test_close_button_has_top_right_layout_contract(self):
        css = Path("app/frontend/styles.css").read_text(encoding="utf-8")
        for marker in (
            ".orders-editor-header",
            "justify-content: space-between !important",
            ".orders-editor-close",
            "align-self: flex-start",
            "width: 36px",
            "height: 36px",
        ):
            self.assertIn(marker, css)

    def test_fix3_account_sync_is_preserved(self):
        html = Path("app/frontend/index.html").read_text(encoding="utf-8")
        js = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn('<select id="orders-edit-account" required>', html)
        self.assertIn('id="orders-edit-account-type" readonly', html)
        self.assertIn("syncAccountType(", js)

    def test_order_actions_are_preserved(self):
        js = Path("app/frontend/orders.js").read_text(encoding="utf-8")
        for marker in (
            'data-order-action="edit"',
            'data-order-action="execute"',
            'data-order-action="cancel"',
            'data-order-action="delete"',
        ):
            self.assertIn(marker, js)

if __name__ == "__main__":
    unittest.main()
