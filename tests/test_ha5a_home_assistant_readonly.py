from __future__ import annotations

import unittest

from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError


class FakeHA5API:
    bearer_role = "READONLY"

    @classmethod
    def user(cls, role: str) -> dict:
        return {
            "id": 51,
            "username": "homeassistant",
            "display_name": "Home Assistant",
            "role": role,
            "enabled": True,
            "must_change_password": False,
            "created_at": "",
            "updated_at": "",
            "last_login_at": "",
        }

    def auth_resolve_api_token(self, token: str):
        if token == "invalid":
            raise InvalidCredentialsError("Token API jest nieprawidłowy.")
        return {
            "session": {
                "id": 0,
                "api_token": True,
                "token_id": 11,
                "client_name": "Home Assistant",
            },
            "user": self.user(type(self).bearer_role),
        }

    def auth_resolve(self, token: str):
        return {
            "session": {"id": 71, "api_token": False},
            "user": self.user("READONLY"),
        }

    def close(self):
        return None


class HA5aHomeAssistantReadOnlyTests(unittest.TestCase):
    def setUp(self):
        FakeHA5API.bearer_role = "READONLY"
        self.app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeHA5API,
            initialize_runtime=False,
        )

    def test_readonly_bearer_can_read_status(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/status",
                headers={"Authorization": "Bearer valid"},
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "service": "inwestor-home-assistant",
                "foundation": "HA5a",
                "read_only": True,
                "private_data_exposed": False,
                "authentication": "bearer_api_token",
                "user_id": 51,
                "username": "homeassistant",
                "role": "READONLY",
                "capabilities": ["status"],
            },
        )

    def test_cookie_is_not_accepted_for_home_assistant_namespace(self):
        with TestClient(self.app) as client:
            client.cookies.set("inwestor_session", "session-token")
            response = client.get("/api/v1/home-assistant/status")
        self.assertEqual(response.status_code, 403)
        self.assertIn("Bearer", response.json()["detail"])

    def test_user_bearer_is_rejected(self):
        FakeHA5API.bearer_role = "USER"
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/status",
                headers={"Authorization": "Bearer valid"},
            )
        self.assertEqual(response.status_code, 403)
        self.assertIn("READONLY", response.json()["detail"])

    def test_admin_bearer_is_rejected(self):
        FakeHA5API.bearer_role = "ADMIN"
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/status",
                headers={"Authorization": "Bearer valid"},
            )
        self.assertEqual(response.status_code, 403)

    def test_invalid_bearer_is_401(self):
        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/home-assistant/status",
                headers={"Authorization": "Bearer invalid"},
            )
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
