import unittest
from app.backend.application import create_app
from app.backend.config import BackendSettings

class FakeAPI:
    def close(self):
        return None

class BackendAuthorizationOpenApiTests(unittest.TestCase):
    def setUp(self):
        self.schema = create_app(
            settings=BackendSettings(),
            api_factory=FakeAPI,
            initialize_runtime=False,
        ).openapi()

    def test_cookie_scheme(self):
        scheme = self.schema["components"]["securitySchemes"]["CookieAuth"]
        self.assertEqual(scheme["type"], "apiKey")
        self.assertEqual(scheme["in"], "cookie")
        self.assertEqual(scheme["name"], "inwestor_session")

    def test_public_routes(self):
        for path, method in (
            ("/api/v1/health", "get"),
            ("/api/v1/auth/login", "post"),
            ("/api/v1/auth/logout", "post"),
        ):
            self.assertFalse(self.schema["paths"][path][method].get("security"))

    def test_protected_routes(self):
        for path, method in (
            ("/api/v1/auth/me", "get"),
            ("/api/v1/portfolio", "get"),
            ("/api/v1/watchlist", "get"),
            ("/api/v1/dashboard", "get"),
            ("/api/v1/orders", "get"),
            ("/api/v1/orders", "post"),
        ):
            security = self.schema["paths"][path][method].get("security", [])
            self.assertIn({"CookieAuth": []}, security)

if __name__ == "__main__":
    unittest.main()
