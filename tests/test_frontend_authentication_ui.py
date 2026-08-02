from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self): pass

class FrontendAuthenticationUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(settings=BackendSettings(auth_required=False), api_factory=FakeAPI, initialize_runtime=False)

    def test_auth_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/auth.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("class AuthView", response.text)

    def test_api_exports_auth_requests(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")
        for marker in ("function getCurrentUser()", "function login(", "function logout()", "/api/v1/auth/login", "/api/v1/auth/me", "/api/v1/auth/logout"):
            self.assertIn(marker, response.text)

    def test_app_bootstraps_auth(self):
        with TestClient(self.app) as client:
            response = client.get("/static/app.js")
        for marker in ('from "./auth.js"', "async function bootstrap()", "await getCurrentUser()", "authView.showLogin"):
            self.assertIn(marker, response.text)

    def test_index_contains_login_and_logout(self):
        with TestClient(self.app) as client:
            response = client.get("/")
        for marker in ('id="auth-overlay"', 'id="auth-login-form"', 'id="auth-username"', 'id="auth-password"', 'id="auth-remember"', 'id="auth-submit"', 'id="logout-button"'):
            self.assertIn(marker, response.text)

    def test_styles_include_auth_overlay(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")
        for marker in (".auth-overlay", ".auth-dialog", ".current-user"):
            self.assertIn(marker, response.text)
