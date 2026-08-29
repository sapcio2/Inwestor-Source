
from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

class FakeAPI:
    bearer_role = "READONLY"

    @classmethod
    def user(cls, role):
        return {
            "id": 4,
            "username": "homeassistant",
            "display_name": "Home Assistant",
            "role": role,
            "enabled": True,
            "must_change_password": False,
            "created_at": "",
            "updated_at": "",
            "last_login_at": "",
        }

    def auth_resolve_api_token(self, token):
        if token == "invalid":
            raise InvalidCredentialsError("invalid")
        return {
            "session": {
                "id": 0,
                "api_token": True,
                "token_id": 16,
                "client_name": "HA",
            },
            "user": self.user(type(self).bearer_role),
        }

    def auth_resolve(self, token):
        return {
            "session": {"id": 70, "api_token": False},
            "user": self.user("READONLY"),
        }

    def health(self):
        return {
            "status": "ok",
            "service": "inwestor-backend",
            "database": "OK",
            "schema_version": 408,
            "plugins": 8,
        }

    def close(self):
        pass


class HA6bHealthMonitoringTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.bearer_role = "READONLY"
        self.app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_readonly_bearer_gets_safe_health_contract(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/health",
                headers={"Authorization": "Bearer valid"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "inwestor-home-assistant",
                "foundation": "HA6b",
                "read_only": True,
                "backend": "online",
                "database": "OK",
                "version": "5.0 RC1",
                "schema_version": 408,
                "plugins": 8,
            },
        )

    def test_cookie_is_rejected(self):
        with TestClient(self.app) as client:
            client.cookies.set("inwestor_session", "session-token")
            response = client.get("/api/v1/home-assistant/health")
        self.assertEqual(response.status_code, 403)

    def test_invalid_bearer_is_401(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/health",
                headers={"Authorization": "Bearer invalid"},
            )
        self.assertEqual(response.status_code, 401)

    def test_user_bearer_is_rejected(self):
        FakeAPI.bearer_role = "USER"
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/health",
                headers={"Authorization": "Bearer valid"},
            )
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
