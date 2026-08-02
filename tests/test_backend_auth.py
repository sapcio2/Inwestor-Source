import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

USER = {"id": 1, "username": "admin", "display_name": "Administrator", "role": "ADMIN",
        "enabled": True, "must_change_password": True, "created_at": "now",
        "updated_at": "now", "last_login_at": "now"}

class Fake:
    closed = 0
    revoked = []
    def auth_login(self, **kwargs):
        if kwargs["password"] != "correct":
            raise InvalidCredentialsError("Nieprawidłowe dane.")
        return {"token": "secret-token", "session": {"id": 7, "expires_at": "tomorrow"}, "user": USER}
    def auth_resolve(self, token):
        if token != "secret-token":
            raise InvalidCredentialsError("Nieprawidłowa sesja.")
        return {"session": {"id": 7}, "user": USER}
    def auth_logout(self, token):
        type(self).revoked.append(token)
        return {"id": 7}
    def close(self):
        type(self).closed += 1

class BackendAuthTests(unittest.TestCase):
    def setUp(self):
        Fake.closed = 0
        Fake.revoked = []
        self.app = create_app(settings=BackendSettings(), api_factory=Fake, initialize_runtime=False)
    def test_login_cookie(self):
        with TestClient(self.app) as client:
            response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "correct"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("HttpOnly", response.headers["set-cookie"])
    def test_invalid(self):
        with TestClient(self.app) as client:
            response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "wrong"})
        self.assertEqual(response.status_code, 401)
    def test_me_logout(self):
        with TestClient(self.app) as client:
            client.cookies.set("inwestor_session", "secret-token")
            self.assertEqual(client.get("/api/v1/auth/me").status_code, 200)
            self.assertEqual(client.post("/api/v1/auth/logout").status_code, 200)
        self.assertEqual(Fake.revoked, ["secret-token"])
