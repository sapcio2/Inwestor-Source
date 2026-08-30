from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

class FakeAPI:
    bearer_role='READONLY'
    @classmethod
    def user(cls,role):
        return {'id':4,'username':'homeassistant','display_name':'Home Assistant','role':role,
                'enabled':True,'must_change_password':False,'created_at':'','updated_at':'','last_login_at':''}
    def auth_resolve_api_token(self,token):
        if token=='invalid': raise InvalidCredentialsError('invalid')
        return {'session':{'id':0,'api_token':True,'token_id':17,'client_name':'HA'},
                'user':self.user(type(self).bearer_role)}
    def auth_resolve(self,token):
        return {'session':{'id':71,'api_token':False},'user':self.user('READONLY')}
    def home_assistant_freshness(self):
        return {
          'full_update':{'status':'SUCCESS','finished_at':'2026-08-28T18:51:51','scope':'FULL','updated':0,'targets':0},
          'quotes':{'status':'SUCCESS','finished_at':'2026-08-30T08:45:00','scope':'GPW','updated':15,'targets':15},
        }
    def close(self): pass

class HA6cDataFreshnessTests(unittest.TestCase):
    def setUp(self):
        FakeAPI.bearer_role='READONLY'
        self.app=create_app(settings=BackendSettings(auth_required=True),api_factory=FakeAPI,initialize_runtime=False)
    def test_readonly_bearer_gets_freshness(self):
        with TestClient(self.app) as c:
            r=c.get('/api/v1/home-assistant/freshness',headers={'Authorization':'Bearer valid'})
        self.assertEqual(r.status_code,200,r.text)
        d=r.json(); self.assertEqual(d['foundation'],'HA6c'); self.assertTrue(d['read_only'])
        self.assertEqual(d['full_update']['status'],'SUCCESS')
        self.assertEqual(d['full_update']['finished_at'],'2026-08-28T18:51:51')
        self.assertEqual(d['quotes']['scope'],'GPW'); self.assertEqual(d['quotes']['updated'],15)
    def test_cookie_rejected(self):
        with TestClient(self.app) as c:
            c.cookies.set('inwestor_session','session-token'); r=c.get('/api/v1/home-assistant/freshness')
        self.assertEqual(r.status_code,403)
    def test_invalid_bearer_401(self):
        with TestClient(self.app) as c:
            r=c.get('/api/v1/home-assistant/freshness',headers={'Authorization':'Bearer invalid'})
        self.assertEqual(r.status_code,401)
    def test_user_bearer_rejected(self):
        FakeAPI.bearer_role='USER'
        with TestClient(self.app) as c:
            r=c.get('/api/v1/home-assistant/freshness',headers={'Authorization':'Bearer valid'})
        self.assertEqual(r.status_code,403)
    def test_no_private_details(self):
        with TestClient(self.app) as c:
            d=c.get('/api/v1/home-assistant/freshness',headers={'Authorization':'Bearer valid'}).json()
        raw=repr(d).lower()
        for word in ('ticker','transaction','account_number','watchlist'): self.assertNotIn(word,raw)

if __name__=='__main__': unittest.main()
