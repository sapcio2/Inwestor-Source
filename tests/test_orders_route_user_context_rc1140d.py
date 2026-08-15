from pathlib import Path
import unittest


class OrdersRouteUserContextRC1140dTests(unittest.TestCase):
    def test_orders_imports_are_syntactically_structured(self):
        text = Path("app/backend/routes/orders.py").read_text(encoding="utf-8")
        self.assertNotIn(
            "from fastapi import (\nfrom app.backend.authorization",
            text,
        )

    def test_every_order_route_uses_current_identity(self):
        text = Path("app/backend/routes/orders.py").read_text(encoding="utf-8")
        for name in (
            "list_orders",
            "get_order",
            "create_order",
            "update_order",
            "execute_order",
            "cancel_order",
            "delete_order",
        ):
            start = text.index(f"def {name}(")
            end = text.find("\n@router.", start)
            block = text[start:] if end < 0 else text[start:end]
            self.assertIn("get_current_identity", block, name)
            self.assertIn('user_id=int(identity.user["id"])', block, name)

    def test_web_dashboard_identity_is_on_route_not_helper(self):
        text = Path("app/backend/routes/web_dashboard.py").read_text(encoding="utf-8")

        helper_start = text.index("def _order_summary(")
        helper_end = text.index("@router.get", helper_start)
        helper = text[helper_start:helper_end]
        self.assertNotIn("get_current_identity", helper)

        route_start = text.index("async def web_dashboard_summary(")
        route = text[route_start:]
        self.assertIn("get_current_identity", route)
        self.assertIn(
            'api.order_list(user_id=int(identity.user["id"]))',
            route,
        )


if __name__ == "__main__":
    unittest.main()
