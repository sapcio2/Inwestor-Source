from __future__ import annotations

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NonblockingSessionTouchContractRC1130cFix4Tests(unittest.TestCase):
    def test_resolve_session_uses_best_effort_touch(self):
        text = (ROOT / "app/core/services/identity.py").read_text(encoding="utf-8")
        self.assertIn("def _touch_session_best_effort", text)
        self.assertIn('self._touch_session_best_effort(row["id"])', text)
        self.assertNotIn(
            'self.connection.execute("UPDATE auth_sessions SET last_seen_at=? WHERE id=?",(self._now(),row["id"])); self.connection.commit()',
            text,
        )

    def test_only_database_locked_is_suppressed(self):
        text = (ROOT / "app/core/services/identity.py").read_text(encoding="utf-8")
        self.assertIn('is_locked = "database is locked" in str(exc).lower()', text)
        self.assertIn("if not is_locked:", text)


if __name__ == "__main__":
    unittest.main()
