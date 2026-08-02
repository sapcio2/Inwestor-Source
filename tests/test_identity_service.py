from datetime import datetime, timedelta, timezone
import sqlite3
import unittest

from app.core.services.identity import (
    IdentityService,
    InvalidCredentialsError,
    UserConflictError,
    UserRole,
)
from app.database.db import init_schema


class IdentityServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        init_schema(self.connection)
        self.service = IdentityService(self.connection)

    def tearDown(self):
        self.connection.close()

    def create_user(self):
        return self.service.create_user(
            username="admin",
            password="BezpieczneHaslo123",
            display_name="Administrator",
            role=UserRole.ADMIN,
        )

    def test_create_and_authenticate(self):
        user = self.create_user()
        authenticated = self.service.authenticate(
            username="ADMIN",
            password="BezpieczneHaslo123",
        )
        self.assertEqual(authenticated.id, user.id)
        self.assertEqual(authenticated.role, "ADMIN")
        self.assertTrue(authenticated.last_login_at)

    def test_duplicate_username_is_rejected(self):
        self.create_user()
        with self.assertRaises(UserConflictError):
            self.create_user()

    def test_wrong_password_is_rejected(self):
        self.create_user()
        with self.assertRaises(InvalidCredentialsError):
            self.service.authenticate(
                username="admin",
                password="ZupelnieInneHaslo123",
            )

    def test_session_token_is_not_stored_raw(self):
        user = self.create_user()
        created = self.service.create_session(user.id, client_name="test")
        row = self.connection.execute(
            "SELECT token_hash FROM auth_sessions WHERE id = ?",
            (created.session.id,),
        ).fetchone()
        self.assertNotEqual(row["token_hash"], created.token)
        self.assertEqual(len(row["token_hash"]), 64)

    def test_resolve_and_revoke_session(self):
        user = self.create_user()
        created = self.service.create_session(user.id)
        session, resolved_user = self.service.resolve_session(created.token)
        self.assertEqual(session.id, created.session.id)
        self.assertEqual(resolved_user.id, user.id)
        self.service.revoke_token(created.token)
        with self.assertRaises(InvalidCredentialsError):
            self.service.resolve_session(created.token)

    def test_disable_user_revokes_session(self):
        user = self.service.create_user(
            username="standard-user",
            password="StandardoweHaslo123",
            display_name="Standard User",
            role=UserRole.USER,
        )
        created = self.service.create_session(user.id)
        self.service.set_enabled(user.id, False)
        with self.assertRaises(InvalidCredentialsError):
            self.service.resolve_session(created.token)

    def test_change_password_revokes_session(self):
        user = self.create_user()
        created = self.service.create_session(user.id)
        self.service.change_password(
            user.id,
            new_password="NoweBezpieczneHaslo456",
        )
        with self.assertRaises(InvalidCredentialsError):
            self.service.resolve_session(created.token)
        self.assertEqual(
            self.service.authenticate(
                username="admin",
                password="NoweBezpieczneHaslo456",
            ).id,
            user.id,
        )

    def test_expired_session_is_rejected(self):
        user = self.create_user()
        created = self.service.create_session(user.id)
        expired = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat(timespec="seconds")
        self.connection.execute(
            "UPDATE auth_sessions SET expires_at = ? WHERE id = ?",
            (expired, created.session.id),
        )
        self.connection.commit()
        with self.assertRaises(InvalidCredentialsError):
            self.service.resolve_session(created.token)


if __name__ == "__main__":
    unittest.main()
