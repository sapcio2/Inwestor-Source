import sqlite3, unittest
from fastapi.testclient import TestClient
from app.api.internal import InwestorAPI
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import IdentityService, UserRole
from app.database.db import init_schema
class T(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:',check_same_thread=False); self.c.row_factory=sqlite3.Row; self.c.execute('PRAGMA foreign_keys=ON'); init_schema(self.c)
        s=IdentityService(self.c); u=s.create_user(username='ha-reader',password='BezpieczneHasloHA456',display_name='HA Reader',role=UserRole.READONLY,must_change_password=False)
        self.api=InwestorAPI(connection=self.c); self.token=self.api.auth_api_token_create(u.id,name='Home Assistant')['token']; api=self.api
        class F:
            def __call__(self): return api
        self.app=create_app(settings=BackendSettings(auth_required=True),api_factory=F(),initialize_runtime=False)
    def tearDown(self): self.c.close()
    def test_bearer_me(self):
        with TestClient(self.app) as client: r=client.get('/api/v1/auth/me',headers={'Authorization':f'Bearer {self.token}'})
        self.assertEqual(r.status_code,200,r.text); self.assertEqual(r.json()['username'],'ha-reader')
    def test_openapi(self):
        s=self.app.openapi()['components']['securitySchemes']['BearerAuth']; self.assertEqual(s['type'],'http'); self.assertEqual(s['scheme'],'bearer')
