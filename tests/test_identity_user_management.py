import sqlite3
import unittest
from app.core.services.identity import IdentityError, IdentityService, InvalidCredentialsError, UserRole
from app.database.db import init_schema

class IdentityUserManagementTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        init_schema(self.connection)
        self.service = IdentityService(self.connection)
        self.admin = self.service.create_user(
            username="admin", password="BezpieczneHaslo123",
            display_name="Administrator", role=UserRole.ADMIN,
            must_change_password=False,
        )
    def tearDown(self): self.connection.close()
    def test_list_and_update_user(self):
        user = self.service.create_user(username="reader", password="CzytelnikHaslo123", role=UserRole.READONLY)
        updated = self.service.update_user(user.id, display_name="Nowy Czytelnik", role=UserRole.USER, must_change_password=False)
        self.assertEqual(updated.role, "USER")
        self.assertEqual(len(self.service.list_users()), 2)
    def test_last_admin_cannot_be_disabled_or_demoted(self):
        with self.assertRaises(IdentityError): self.service.set_enabled(self.admin.id, False)
        with self.assertRaises(IdentityError): self.service.update_user(self.admin.id, role=UserRole.USER)
    def test_change_own_password(self):
        session = self.service.create_session(self.admin.id)
        with self.assertRaises(InvalidCredentialsError):
            self.service.change_own_password(self.admin.id, current_password="ZleHaslo123AA", new_password="NoweBezpieczneHaslo456")
        changed = self.service.change_own_password(self.admin.id, current_password="BezpieczneHaslo123", new_password="NoweBezpieczneHaslo456")
        self.assertFalse(changed.must_change_password)
        with self.assertRaises(InvalidCredentialsError): self.service.resolve_session(session.token)
    def test_reset_password_requires_change(self):
        user = self.service.create_user(username="reader", password="CzytelnikHaslo123", must_change_password=False)
        self.assertTrue(self.service.reset_password(user.id, new_password="ResetowaneHaslo456").must_change_password)

if __name__ == "__main__": unittest.main()
