import unittest
from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

ORDER = {
    "id": 1,
    "created_at": "2026-08-02T10:00:00",
    "account_number": "ACC-1",
    "account_type": "ZWYKLY",
    "ticker": "PZU",
    "side": "BUY",
    "quantity": 10.0,
    "limit_price": 50.0,
    "reserved_amount": 500.0,
    "currency": "PLN",
    "status": "ACTIVE",
    "source": "WEB",
    "note": "",
}

class FakeAuthorizationAPI:
    role = "ADMIN"
    create_calls = 0

    def auth_resolve(self, token):
        if token == "invalid":
            raise InvalidCredentialsError("Sesja jest nieprawidłowa.")
        return {
            "session": {"id": 1},
            "user": {
                "id": 1,
                "username": "tester",
                "display_name": "Tester",
                "role": type(self).role,
                "enabled": True,
                "must_change_password": False,
                "created_at": "",
                "updated_at": "",
                "last_login_at": "",
            },
        }

    def portfolio_summary(self, *, user_id=None):
        return {
            "summary": {
                "position_count": 0,
                "value_pln": 0.0,
                "gain_pln": 0.0,
                "gain_pct": 0.0,
                "total_cash_pln": 0.0,
                "reserved_cash_pln": 0.0,
                "available_cash_pln": 0.0,
                "net_worth_pln": 0.0,
            },
            "cash": {
                "total": 0.0,
                "reserved": 0.0,
                "available": 0.0,
                "accounts": [],
            },
            "allocation": {
                "markets": [],
                "sectors": [],
                "currencies": [],
                "account_types": [],
            },
            "positions": [],
        }

    def order_list(self, **filters):
        return {
            "total": 1,
            "active_count": 1,
            "reserved_total": 500.0,
            "items": [ORDER],
        }

    def order_create(self, **values):
        type(self).create_calls += 1
        return ORDER

    def close(self):
        return None

class BackendAuthorizationTests(unittest.TestCase):
    def setUp(self):
        FakeAuthorizationAPI.role = "ADMIN"
        FakeAuthorizationAPI.create_calls = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeAuthorizationAPI,
            initialize_runtime=False,
        )

    def client(self, token="valid"):
        client = TestClient(self.app)
        client.cookies.set("inwestor_session", token)
        return client

    def payload(self):
        return {
            "account_number": "ACC-1",
            "account_type": "ZWYKLY",
            "ticker": "PZU",
            "side": "BUY",
            "quantity": 10,
            "limit_price": 50,
            "currency": "PLN",
            "note": "",
        }

    def test_missing_session_returns_401(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/portfolio")
        self.assertEqual(response.status_code, 401)

    def test_invalid_session_returns_401(self):
        with self.client("invalid") as client:
            response = client.get("/api/v1/portfolio")
        self.assertEqual(response.status_code, 401)

    def test_readonly_can_read(self):
        FakeAuthorizationAPI.role = "READONLY"
        with self.client() as client:
            self.assertEqual(client.get("/api/v1/portfolio").status_code, 200)
            self.assertEqual(client.get("/api/v1/orders").status_code, 200)

    def test_readonly_cannot_write(self):
        FakeAuthorizationAPI.role = "READONLY"
        with self.client() as client:
            response = client.post("/api/v1/orders", json=self.payload())
        self.assertEqual(response.status_code, 403)
        self.assertEqual(FakeAuthorizationAPI.create_calls, 0)

    def test_user_can_write(self):
        FakeAuthorizationAPI.role = "USER"
        with self.client() as client:
            response = client.post("/api/v1/orders", json=self.payload())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(FakeAuthorizationAPI.create_calls, 1)

    def test_admin_can_write(self):
        FakeAuthorizationAPI.role = "ADMIN"
        with self.client() as client:
            response = client.post("/api/v1/orders", json=self.payload())
        self.assertEqual(response.status_code, 201)

if __name__ == "__main__":
    unittest.main()
