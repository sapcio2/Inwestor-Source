import unittest
from fastapi.testclient import TestClient

from app.backend.application import create_app
from app.backend.config import BackendSettings

USER = {
    "id": 1,
    "username": "admin",
    "display_name": "Administrator",
    "role": "ADMIN",
    "enabled": True,
    "must_change_password": False,
    "created_at": "",
    "updated_at": "",
    "last_login_at": "",
}

SESSIONS = [
    {
        "id": 10,
        "user_id": 1,
        "created_at": "2026-08-02T08:00:00+00:00",
        "expires_at": "2026-08-03T08:00:00+00:00",
        "last_seen_at": "2026-08-02T08:30:00+00:00",
        "revoked_at": "",
        "client_name": "Laptop",
        "remote_address": "192.168.1.10",
        "user_agent": "Browser",
        "revoked": False,
    },
    {
        "id": 11,
        "user_id": 1,
        "created_at": "2026-08-02T08:00:00+00:00",
        "expires_at": "2026-08-03T08:00:00+00:00",
        "last_seen_at": "2026-08-02T08:20:00+00:00",
        "revoked_at": "",
        "client_name": "Home Assistant",
        "remote_address": "192.168.1.20",
        "user_agent": "HA",
        "revoked": False,
    },
]

class FakeSessionAPI:
    revoked = []
    logout_all_arguments = []
    rotated = 0

    def auth_resolve(self, token):
        return {"session": SESSIONS[0], "user": USER}

    def auth_sessions(self, user_id):
        return list(SESSIONS)

    def auth_revoke_session(self, user_id, session_id):
        type(self).revoked.append((user_id, session_id))
        return dict(SESSIONS[0])

    def auth_logout_all(self, user_id, *, except_session_id=None):
        type(self).logout_all_arguments.append((user_id, except_session_id))
        return 1 if except_session_id is not None else 2

    def auth_rotate(self, token):
        type(self).rotated += 1
        return {
            "token": "rotated-token",
            "session": dict(SESSIONS[0]),
            "user": USER,
        }

    def close(self):
        return None

class BackendSessionManagementTests(unittest.TestCase):
    def setUp(self):
        FakeSessionAPI.revoked = []
        FakeSessionAPI.logout_all_arguments = []
        FakeSessionAPI.rotated = 0
        self.app = create_app(
            settings=BackendSettings(auth_required=True),
            api_factory=FakeSessionAPI,
            initialize_runtime=False,
        )

    def client(self):
        client = TestClient(self.app)
        client.cookies.set("inwestor_session", "current-token")
        return client

    def test_list_marks_current_session(self):
        with self.client() as client:
            response = client.get("/api/v1/auth/sessions")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 2)
        self.assertTrue(data["items"][0]["current"])
        self.assertFalse(data["items"][1]["current"])

    def test_revoke_other_session(self):
        with self.client() as client:
            response = client.delete("/api/v1/auth/sessions/11")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FakeSessionAPI.revoked, [(1, 11)])
        self.assertFalse(response.json()["current_session_revoked"])

    def test_revoke_current_deletes_cookie(self):
        with self.client() as client:
            response = client.delete("/api/v1/auth/sessions/10")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["current_session_revoked"])
        self.assertIn("Max-Age=0", response.headers["set-cookie"])

    def test_logout_all_keeps_current_by_default(self):
        with self.client() as client:
            response = client.post("/api/v1/auth/logout-all")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FakeSessionAPI.logout_all_arguments, [(1, 10)])
        self.assertTrue(response.json()["kept_current"])

    def test_logout_all_can_include_current(self):
        with self.client() as client:
            response = client.post(
                "/api/v1/auth/logout-all",
                params={"keep_current": "false"},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FakeSessionAPI.logout_all_arguments, [(1, None)])
        self.assertIn("Max-Age=0", response.headers["set-cookie"])

    def test_rotate_sets_new_cookie(self):
        with self.client() as client:
            response = client.post("/api/v1/auth/rotate")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FakeSessionAPI.rotated, 1)
        self.assertIn(
            "inwestor_session=rotated-token",
            response.headers["set-cookie"],
        )
        self.assertTrue(response.json()["session"]["current"])

if __name__ == "__main__":
    unittest.main()
