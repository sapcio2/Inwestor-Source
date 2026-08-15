from pathlib import Path
import unittest


class SessionSwitchPrivateViewIsolationRC1140cFix3Tests(unittest.TestCase):
    def test_frontend_identity_guard_is_loaded(self):
        index = Path("app/frontend/index.html").read_text(encoding="utf-8")
        guard = Path("app/frontend/session_identity_guard.js").read_text(encoding="utf-8")
        self.assertIn("/static/session_identity_guard.js", index)
        self.assertIn("/api/v1/auth/me", guard)
        self.assertIn("sessionStorage", guard)
        self.assertIn("window.location.reload()", guard)

    def test_financial_health_route_passes_current_user(self):
        text = Path("app/backend/routes/portfolio.py").read_text(encoding="utf-8")
        self.assertIn(
            'api.portfolio_financial_health(user_id=int(identity.user["id"]))',
            text,
        )

    def test_financial_health_backend_accepts_user_id(self):
        service = Path("app/backend/portfolio_financial_health.py").read_text(encoding="utf-8")
        internal = Path("app/api/internal.py").read_text(encoding="utf-8")
        self.assertIn("user_id=user_id", service)
        self.assertIn(
            "def portfolio_financial_health(self, *, user_id: int | None = None)",
            internal,
        )


if __name__ == "__main__":
    unittest.main()
