import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings

ADMIN={"id":1,"username":"admin","display_name":"Administrator","role":"ADMIN","enabled":True,"must_change_password":False,"created_at":"","updated_at":"","last_login_at":""}
USER={"id":2,"username":"reader","display_name":"Czytelnik","role":"READONLY","enabled":True,"must_change_password":True,"created_at":"","updated_at":"","last_login_at":""}

class FakeUserAPI:
    role="ADMIN"
    def auth_resolve(self, token):
        user=dict(ADMIN); user["role"]=type(self).role
        return {"session":{"id":10},"user":user}
    def auth_users_list(self): return [dict(ADMIN),dict(USER)]
    def auth_user_get(self,user_id): return dict(ADMIN if user_id==1 else USER)
    def auth_user_create(self,**values):
        result=dict(USER); result["username"]=values["username"]; result["role"]=values["role"]; return result
    def auth_user_update(self,user_id,**values):
        result=dict(USER); result.update({k:v for k,v in values.items() if v is not None}); return result
    def auth_user_set_enabled(self,user_id,enabled):
        result=dict(USER); result["enabled"]=enabled; return result
    def auth_user_reset_password(self,user_id,*,new_password):
        result=dict(USER); result["must_change_password"]=True; return result
    def close(self): pass

class BackendUserManagementTests(unittest.TestCase):
    def setUp(self):
        FakeUserAPI.role="ADMIN"
        self.app=create_app(settings=BackendSettings(auth_required=True),api_factory=FakeUserAPI,initialize_runtime=False)
    def client(self):
        c=TestClient(self.app); c.cookies.set("inwestor_session","valid"); return c
    def test_admin_can_list_create_disable_reset(self):
        with self.client() as c:
            self.assertEqual(c.get("/api/v1/users").status_code,200)
            self.assertEqual(c.post("/api/v1/users",json={"username":"newuser","password":"NowyUzytkownik123","role":"USER"}).status_code,201)
            self.assertEqual(c.post("/api/v1/users/2/disable").status_code,200)
            self.assertEqual(c.post("/api/v1/users/2/reset-password",json={"new_password":"ResetowaneHaslo456"}).status_code,200)
    def test_non_admin_forbidden(self):
        FakeUserAPI.role="USER"
        with self.client() as c: self.assertEqual(c.get("/api/v1/users").status_code,403)
    def test_admin_cannot_disable_self(self):
        with self.client() as c: self.assertEqual(c.post("/api/v1/users/1/disable").status_code,409)

if __name__ == "__main__": unittest.main()
