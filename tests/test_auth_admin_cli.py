import io
import unittest
from unittest.mock import MagicMock, patch
from app.core.services.identity import UserIdentity
from deployment.auth_admin_cli import main

class AuthAdminCliTests(unittest.TestCase):
    @patch("deployment.auth_admin_cli.connect")
    @patch("deployment.auth_admin_cli.IdentityService")
    def test_create(self, service, connect):
        connect.return_value = MagicMock()
        service.return_value.create_user.return_value = UserIdentity(
            id=1, username="admin", display_name="Administrator", role="ADMIN", enabled=True,
            must_change_password=True, created_at="now", updated_at="now", last_login_at="")
        with patch("sys.stdin", io.StringIO("BezpieczneHaslo123\n")):
            self.assertEqual(main(["--password-stdin"]), 0)
