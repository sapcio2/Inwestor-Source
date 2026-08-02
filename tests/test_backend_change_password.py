import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

USER={"id":1,"username":"admin","display_name":"Administrator","role":"ADMIN","enabled":True,"must_change_password":False,"created_at":"","updated_at":"","last_login_at":""}
class Fake:
    def auth_resolve(self,token): return {"session":{"id":10},"user":USER}
    def auth_change_own_password(self,user_id,*,current_password,new_password):
        if current_password!="current": raise InvalidCredentialsError("Obecne hasło jest nieprawidłowe.")
        return dict(USER)
    def close(self): pass
class BackendChangePasswordTests(unittest.TestCase):
    def setUp(self): self.app=create_app(settings=BackendSettings(auth_required=True),api_factory=Fake,initialize_runtime=False)
    def client(self):
        c=TestClient(self.app); c.cookies.set("inwestor_session","valid"); return c
    def test_change_password(self):
        with self.client() as c:
            r=c.post("/api/v1/auth/change-password",json={"current_password":"current","new_password":"NoweBezpieczneHaslo456"})
        self.assertEqual(r.status_code,200); self.assertIn("Max-Age=0",r.headers["set-cookie"])
    def test_wrong_current_password(self):
        with self.client() as c:
            r=c.post("/api/v1/auth/change-password",json={"current_password":"wrong","new_password":"NoweBezpieczneHaslo456"})
        self.assertEqual(r.status_code,401)
if __name__ == "__main__": unittest.main()
