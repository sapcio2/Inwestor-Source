from __future__ import annotations

import unittest
from dataclasses import dataclass
from types import SimpleNamespace

from app.backend.authorization import get_current_identity


@dataclass
class _FakeAPI:
    expected_token: str
    called_with: str | None = None

    def auth_resolve(self, token: str):
        self.called_with = token
        if token != self.expected_token:
            raise AssertionError(f"unexpected token: {token!r}")
        return {
            "session": {"id": 17},
            "user": {
                "id": 3,
                "username": "sapcio",
                "display_name": "sapcio",
                "role": "ADMIN",
                "enabled": True,
                "must_change_password": False,
                "created_at": "",
                "updated_at": "",
                "last_login_at": "",
            },
        }


class _FakeRequest:
    def __init__(self, *, cookie_name: str, cookies: dict[str, str]):
        self.cookies = cookies
        self.app = SimpleNamespace(
            state=SimpleNamespace(
                settings=SimpleNamespace(
                    auth_required=True,
                    auth_cookie_name=cookie_name,
                )
            )
        )


class S9bDynamicAuthCookieResolutionTests(unittest.TestCase):
    def test_custom_cookie_name_is_used_for_rest_auth(self):
        api = _FakeAPI(expected_token="custom-token")
        request = _FakeRequest(
            cookie_name="inwestor_s9b_test_session",
            cookies={"inwestor_s9b_test_session": "custom-token"},
        )
        identity = get_current_identity(request=request, token=None, api=api)
        self.assertEqual(api.called_with, "custom-token")
        self.assertEqual(identity.user["username"], "sapcio")

    def test_dynamic_cookie_wins_over_static_security_cookie(self):
        api = _FakeAPI(expected_token="dynamic-token")
        request = _FakeRequest(
            cookie_name="custom_session",
            cookies={
                "custom_session": "dynamic-token",
                "inwestor_session": "stale-static-token",
            },
        )
        identity = get_current_identity(
            request=request,
            token="stale-static-token",
            api=api,
        )
        self.assertEqual(api.called_with, "dynamic-token")
        self.assertEqual(identity.user["role"], "ADMIN")

    def test_default_cookie_name_still_works(self):
        api = _FakeAPI(expected_token="default-token")
        request = _FakeRequest(
            cookie_name="inwestor_session",
            cookies={"inwestor_session": "default-token"},
        )
        identity = get_current_identity(
            request=request,
            token="default-token",
            api=api,
        )
        self.assertEqual(api.called_with, "default-token")
        self.assertTrue(identity.user["enabled"])


if __name__ == "__main__":
    unittest.main()
