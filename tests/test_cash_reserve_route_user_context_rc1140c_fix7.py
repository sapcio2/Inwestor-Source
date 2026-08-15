from __future__ import annotations

from pathlib import Path
import unittest


class CashReserveRouteUserContextRC1140cFix7Tests(unittest.TestCase):
    def test_get_and_put_pass_current_user_id(self):
        text = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertIn("get_current_identity", text)

        start = text.index("def cash_reserve_setting(")
        end = text.find("\n@router.", start)
        get_block = text[start:] if end < 0 else text[start:end]
        self.assertIn('user_id=int(identity.user["id"])', get_block)

        start = text.index("def cash_reserve_setting_update(")
        end = text.find("\n@router.", start)
        put_block = text[start:] if end < 0 else text[start:end]
        self.assertIn('user_id=int(identity.user["id"])', put_block)

    def test_internal_api_accepts_user_id(self):
        text = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = text.index("def cash_reserve_setting(")
        end = text.index("def portfolio_summary(", start)
        block = text[start:end]
        self.assertIn("user_id: int | None = None", block)
        self.assertIn("user_cash_reserve_pct", block)
        self.assertIn("save_user_cash_reserve_pct", block)


if __name__ == "__main__":
    unittest.main()
