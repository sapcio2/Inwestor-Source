import unittest
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self):
        return None

class SessionManagementOpenApiTests(unittest.TestCase):
    def setUp(self):
        self.schema = create_app(
            settings=BackendSettings(),
            api_factory=FakeAPI,
            initialize_runtime=False,
        ).openapi()

    def test_session_routes_exist_and_are_protected(self):
        routes = (
            ("/api/v1/auth/sessions", "get", "auth.sessions.list"),
            ("/api/v1/auth/sessions/{session_id}", "delete", "auth.sessions.revoke"),
            ("/api/v1/auth/logout-all", "post", "auth.sessions.logout_all"),
            ("/api/v1/auth/rotate", "post", "auth.sessions.rotate"),
        )
        for path, method, operation_id in routes:
            operation = self.schema["paths"][path][method]
            self.assertEqual(operation["operationId"], operation_id)
            self.assertIn(
                {"CookieAuth": []},
                operation.get("security", []),
            )

if __name__ == "__main__":
    unittest.main()
