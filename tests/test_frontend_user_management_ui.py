from __future__ import annotations

import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self): pass

class FrontendUserManagementUiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            settings=BackendSettings(auth_required=False),
            api_factory=FakeAPI,
            initialize_runtime=False,
        )

    def test_users_module_is_available(self):
        with TestClient(self.app) as client:
            response = client.get("/static/users.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("class UserManagementView", response.text)
        self.assertIn("Hasło musi mieć co najmniej 12 znaków", response.text)

    def test_api_exports_user_management_requests(self):
        with TestClient(self.app) as client:
            response = client.get("/static/api.js")
        for marker in (
            "function getUsers()",
            "function createUser(user)",
            "function updateUser(userId, changes)",
            "function setUserEnabled(userId, enabled)",
            "function resetUserPassword(userId, newPassword)",
        ):
            self.assertIn(marker, response.text)

    def test_index_contains_admin_panel(self):
        with TestClient(self.app) as client:
            response = client.get("/")
        for marker in (
            'id="users-tab"',
            'id="users-view"',
            'id="user-create-form"',
            'id="user-username"',
            'id="user-password"',
            'minlength="12"',
            'id="users-items-body"',
        ):
            self.assertIn(marker, response.text)

    def test_styles_include_user_management(self):
        with TestClient(self.app) as client:
            response = client.get("/static/styles.css")
        for marker in (
            ".users-layout",
            ".user-create-form",
            ".user-actions",
            ".user-enabled",
            ".user-disabled",
        ):
            self.assertIn(marker, response.text)
