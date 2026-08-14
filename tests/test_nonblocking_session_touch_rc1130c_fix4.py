from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import Mock

from app.core.services.identity import IdentityService


class NonblockingSessionTouchRC1130cFix4Tests(unittest.TestCase):
    def test_locked_last_seen_touch_does_not_break_request(self):
        connection = Mock()
        connection.execute.side_effect = sqlite3.OperationalError("database is locked")
        service = IdentityService(connection)
        service._touch_session_best_effort(123)
        connection.rollback.assert_called_once_with()

    def test_successful_last_seen_touch_commits(self):
        connection = Mock()
        service = IdentityService(connection)
        service._touch_session_best_effort(123)
        connection.execute.assert_called_once()
        connection.commit.assert_called_once_with()
        connection.rollback.assert_not_called()

    def test_non_lock_operational_error_is_not_silently_hidden(self):
        connection = Mock()
        connection.execute.side_effect = sqlite3.OperationalError("no such table: auth_sessions")
        service = IdentityService(connection)
        with self.assertRaises(sqlite3.OperationalError):
            service._touch_session_best_effort(123)
        connection.rollback.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
