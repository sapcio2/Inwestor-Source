import sqlite3, unittest
from app.api.internal import InwestorAPI
from app.core.services.identity import IdentityService, InvalidCredentialsError, UserRole
from app.database.db import init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION
class T(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:'); self.c.row_factory=sqlite3.Row; self.c.execute('PRAGMA foreign_keys=ON'); init_schema(self.c)
        s=IdentityService(self.c); self.u=s.create_user(username='homeassistant',password='BezpieczneHasloHA123',display_name='Home Assistant',role=UserRole.READONLY,must_change_password=False)
        self.api=InwestorAPI(connection=self.c)
    def tearDown(self): self.c.close()
    def test_schema_and_table(self):
        self.assertEqual(TARGET_SCHEMA_VERSION,409)
        self.assertIsNotNone(self.c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='auth_api_tokens'").fetchone())
    def test_create_resolve_revoke(self):
        x=self.api.auth_api_token_create(self.u.id,name='Home Assistant'); self.assertTrue(x['token'].startswith('inv_'))
        h=self.c.execute('SELECT token_hash FROM auth_api_tokens WHERE id=?',(x['item']['id'],)).fetchone()[0]; self.assertNotEqual(h,x['token']); self.assertEqual(len(h),64)
        self.assertEqual(self.api.auth_resolve_api_token(x['token'])['user']['role'],'READONLY')
        self.api.auth_api_token_revoke(self.u.id,x['item']['id'])
        with self.assertRaises(InvalidCredentialsError): self.api.auth_resolve_api_token(x['token'])
