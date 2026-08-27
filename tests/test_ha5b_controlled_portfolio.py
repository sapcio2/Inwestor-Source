from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

class FakeHA5bAPI:
    source_user_id = 2
    requested_portfolio_user_id = None
    def auth_resolve_api_token(self, token: str):
        if token == "invalid":
            raise InvalidCredentialsError("invalid")
        return {
            "session":{"id":0,"api_token":True,"token_id":12,"client_name":"HA"},
            "user":{"id":4,"username":"homeassistant","display_name":"Home Assistant",
                    "role":"READONLY","enabled":True,"must_change_password":False,
                    "created_at":"","updated_at":"","last_login_at":""},
        }
    def auth_resolve(self, token: str):
        raise InvalidCredentialsError("cookie not used")
    def home_assistant_source_user_id(self, reader_user_id: int):
        self.assert_reader = reader_user_id
        return type(self).source_user_id
    def portfolio_summary(self, *, user_id=None):
        type(self).requested_portfolio_user_id = user_id
        return {
            "summary":{
                "position_count":15,"value_pln":129136.13,"gain_pln":-2144.11,
                "gain_pct":-1.63,"total_cash_pln":607.8,"reserved_cash_pln":0.0,
                "available_cash_pln":607.8,"net_worth_pln":129743.93,
            },
            "positions":[{"ticker":"SECRET","shares":999}],
            "cash":{"accounts":[{"account_number":"SECRET"}]},
        }
    def close(self): pass

class HA5bRouteTests(unittest.TestCase):
    def setUp(self):
        FakeHA5bAPI.source_user_id=2
        FakeHA5bAPI.requested_portfolio_user_id=None
        self.app=create_app(settings=BackendSettings(auth_required=True),
                            api_factory=FakeHA5bAPI,initialize_runtime=False)

    def test_granted_reader_gets_only_aggregate_summary(self):
        with TestClient(self.app) as c:
            r=c.get("/api/v1/home-assistant/portfolio",
                    headers={"Authorization":"Bearer valid"})
        self.assertEqual(r.status_code,200,r.text)
        data=r.json()
        self.assertEqual(data["reader_user_id"],4)
        self.assertEqual(data["source_user_id"],2)
        self.assertEqual(data["summary"]["position_count"],15)
        self.assertNotIn("positions",data)
        self.assertNotIn("cash",data)
        self.assertNotIn("ticker",r.text.lower())
        self.assertNotIn("account_number",r.text.lower())
        self.assertEqual(FakeHA5bAPI.requested_portfolio_user_id,2)

    def test_missing_grant_is_403_and_portfolio_is_not_read(self):
        FakeHA5bAPI.source_user_id=None
        with TestClient(self.app) as c:
            r=c.get("/api/v1/home-assistant/portfolio",
                    headers={"Authorization":"Bearer valid"})
        self.assertEqual(r.status_code,403)
        self.assertIsNone(FakeHA5bAPI.requested_portfolio_user_id)

if __name__=="__main__":
    unittest.main()
