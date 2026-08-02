import unittest
from app.backend.application import create_app
from app.backend.config import BackendSettings
class Fake:
    def close(self): pass
class Tests(unittest.TestCase):
    def test_routes(self):
        schema=create_app(settings=BackendSettings(),api_factory=Fake,initialize_runtime=False).openapi()
        routes=(("/api/v1/users","get","users.list"),("/api/v1/users","post","users.create"),("/api/v1/users/{user_id}","patch","users.update"),("/api/v1/users/{user_id}/reset-password","post","users.reset_password"),("/api/v1/auth/change-password","post","auth.change_password"))
        for path,method,opid in routes:
            op=schema["paths"][path][method]
            self.assertEqual(op["operationId"],opid)
            self.assertIn({"CookieAuth":[]},op.get("security",[]))
        self.assertIn("Users",{tag["name"] for tag in schema["tags"]})
if __name__ == "__main__": unittest.main()
