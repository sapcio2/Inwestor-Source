import sqlite3
import unittest

from app.core.services.identity import (
    IdentityService,
    InvalidCredentialsError,
    SessionNotFoundError,
    UserRole,
)
from app.database.db import init_schema

class IdentitySessionManagementTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        init_schema(self.connection)
        self.service = IdentityService(self.connection)
        self.user = self.service.create_user(
            username="admin",
            password="BezpieczneHaslo123",
            display_name="Administrator",
            role=UserRole.ADMIN,
        )

    def tearDown(self):
        self.connection.close()

    def test_list_sessions_returns_only_active(self):
        first = self.service.create_session(
            self.user.id,
            client_name="Laptop",
        )
        second = self.service.create_session(
            self.user.id,
            client_name="Telefon",
        )
        self.service.revoke_session(
            self.user.id,
            second.session.id,
        )
        sessions = self.service.list_sessions(self.user.id)
        self.assertEqual([item.id for item in sessions], [first.session.id])

    def test_cannot_revoke_foreign_session(self):
        second_user = self.service.create_user(
            username="other",
            password="DrugieBezpieczneHaslo123",
            display_name="Other",
        )
        foreign = self.service.create_session(second_user.id)
        with self.assertRaises(SessionNotFoundError):
            self.service.revoke_session(
                self.user.id,
                foreign.session.id,
            )

    def test_revoke_other_sessions_keeps_current(self):
        current = self.service.create_session(
            self.user.id,
            client_name="Laptop",
        )
        self.service.create_session(self.user.id, client_name="Telefon")
        self.service.create_session(self.user.id, client_name="Home Assistant")
        count = self.service.revoke_user_sessions(
            self.user.id,
            except_session_id=current.session.id,
        )
        self.assertEqual(count, 2)
        self.assertEqual(len(self.service.list_sessions(self.user.id)), 1)
        self.service.resolve_session(current.token)

    def test_rotate_invalidates_old_token(self):
        current = self.service.create_session(self.user.id)
        rotated = self.service.rotate_session(current.token)
        self.assertNotEqual(rotated.token, current.token)
        self.assertEqual(rotated.session.id, current.session.id)
        with self.assertRaises(InvalidCredentialsError):
            self.service.resolve_session(current.token)
        session, user = self.service.resolve_session(rotated.token)
        self.assertEqual(session.id, current.session.id)
        self.assertEqual(user.id, self.user.id)

if __name__ == "__main__":
    unittest.main()
