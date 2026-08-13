from pathlib import Path
import unittest

class WebOrdersManagementContractRC1120eTests(unittest.TestCase):
    def test_api_exposes_mutations(self):
        text=Path("app/frontend/api.js").read_text(encoding="utf-8")
        for marker in ("function createOrder(","function updateOrder(","function executeOrder(","function cancelOrder(","function deleteOrder(","/execute","/cancel",'method: "DELETE"'):
            self.assertIn(marker,text)

    def test_ui_exposes_workflow(self):
        text=Path("app/frontend/index.html").read_text(encoding="utf-8")
        for marker in ('id="orders-add-button"','id="orders-editor"','id="orders-editor-form"','id="orders-edit-account"','id="orders-edit-ticker"','id="orders-edit-side"','id="orders-edit-quantity"','id="orders-edit-limit"','id="orders-edit-currency"',">Akcje<"):
            self.assertIn(marker,text)

    def test_orders_module_has_explicit_actions(self):
        text=Path("app/frontend/orders.js").read_text(encoding="utf-8")
        for marker in ('data-order-action="edit"','data-order-action="execute"','data-order-action="cancel"','data-order-action="delete"',"await createOrder(payload)","await updateOrder(this.editingId, payload)","await this.runAction(() => executeOrder(item.id))","await this.runAction(() => cancelOrder(item.id))","await this.runAction(() => deleteOrder(item.id))"):
            self.assertIn(marker,text)

    def test_delete_only_cancelled_in_ui(self):
        text=Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn('const isCancelled = status === "CANCELLED"',text)
        self.assertIn('toUpperCase() !== "CANCELLED"',text)

    def test_no_auto_execute(self):
        text=Path("app/frontend/orders.js").read_text(encoding="utf-8")
        self.assertIn("confirm(",text)
        self.assertNotIn("AUTO_EXECUTE",text)

if __name__=="__main__":
    unittest.main()
