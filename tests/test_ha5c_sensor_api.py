from __future__ import annotations
import unittest
from fastapi.testclient import TestClient
from app.backend.application import create_app
from app.backend.config import BackendSettings
from app.core.services.identity import InvalidCredentialsError

class FakeHA5cAPI:
    source_user_id=1
    requested_portfolio_user_id=None
    def auth_resolve_api_token(self, token):
        if token=="invalid": raise InvalidCredentialsError("invalid")
        return {"session":{"id":0,"api_token":True,"token_id":15,"client_name":"HA"},
                "user":{"id":4,"username":"homeassistant","display_name":"Home Assistant",
                "role":"READONLY","enabled":True,"must_change_password":False,
                "created_at":"","updated_at":"","last_login_at":""}}
    def auth_resolve(self, token): raise InvalidCredentialsError("cookie not used")
    def home_assistant_source_user_id(self, reader_user_id):
        return type(self).source_user_id
    def portfolio_summary(self, *, user_id=None):
        type(self).requested_portfolio_user_id=user_id
        return {"summary":{"position_count":15,"value_pln":135380.458785629,
        "gain_pln":-1020.0306181147653,"gain_pct":-0.7478203506260798,
        "total_cash_pln":27673.09,"reserved_cash_pln":0.0,
        "available_cash_pln":27673.09,"net_worth_pln":163053.54878562898},
        "positions":[{"ticker":"SECRET","shares":999}]}
    def close(self): pass

class HA5cSensorAPITests(unittest.TestCase):
    def setUp(self):
        FakeHA5cAPI.source_user_id=1; FakeHA5cAPI.requested_portfolio_user_id=None
        self.app=create_app(settings=BackendSettings(auth_required=True),
                            api_factory=FakeHA5cAPI,initialize_runtime=False)
    def test_stable_sensor_contract(self):
        with TestClient(self.app) as c:
            r=c.get("/api/v1/home-assistant/sensors",headers={"Authorization":"Bearer valid"})
        self.assertEqual(r.status_code,200,r.text)
        d=r.json(); self.assertEqual(d["foundation"],"HA5c")
        self.assertEqual(d["reader_user_id"],4); self.assertEqual(d["source_user_id"],1)
        self.assertEqual(FakeHA5cAPI.requested_portfolio_user_id,1)
        s={x["key"]:x for x in d["sensors"]}
        self.assertEqual(set(s),{"portfolio_value","net_worth","cash_available","gain","gain_pct","position_count"})
        self.assertEqual(s["portfolio_value"],{"key":"portfolio_value","name":"Wartość portfela","value":135380.46,"unit":"PLN","precision":2})
        self.assertEqual(s["gain_pct"]["value"],-0.75)
        self.assertEqual(s["position_count"]["value"],15)
        for forbidden in ("ticker","shares","account_number","positions","trades"):
            self.assertNotIn(forbidden,r.text.lower())
    def test_missing_grant_is_403(self):
        FakeHA5cAPI.source_user_id=None
        with TestClient(self.app) as c:
            r=c.get("/api/v1/home-assistant/sensors",headers={"Authorization":"Bearer valid"})
        self.assertEqual(r.status_code,403)
        self.assertIsNone(FakeHA5cAPI.requested_portfolio_user_id)
    def test_invalid_bearer_is_401(self):
        with TestClient(self.app) as c:
            r=c.get("/api/v1/home-assistant/sensors",headers={"Authorization":"Bearer invalid"})
        self.assertEqual(r.status_code,401)
if __name__=="__main__": unittest.main()
