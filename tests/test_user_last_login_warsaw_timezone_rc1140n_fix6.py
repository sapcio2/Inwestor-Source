from __future__ import annotations

import unittest
from pathlib import Path


class UserLastLoginWarsawTimezoneRC1140nFix6Tests(unittest.TestCase):
    def setUp(self):
        self.users_js = Path("app/frontend/users.js").read_text(encoding="utf-8")

    def test_last_login_uses_warsaw_timezone(self):
        self.assertIn('new Intl.DateTimeFormat("en-GB"', self.users_js)
        self.assertIn('timeZone: "Europe/Warsaw"', self.users_js)
        self.assertIn('hourCycle: "h23"', self.users_js)
        self.assertIn("formatter.formatToParts(parsed)", self.users_js)

    def test_last_login_keeps_compact_numeric_format(self):
        self.assertIn(
            "`${parts.year}-${parts.month}-${parts.day} `",
            self.users_js,
        )
        self.assertIn(
            "`${parts.hour}:${parts.minute}:${parts.second}`",
            self.users_js,
        )
        self.assertIn("user-last-login", self.users_js)

    def test_invalid_timestamp_has_safe_fallback(self):
        self.assertIn("Number.isNaN(parsed.getTime())", self.users_js)
        self.assertIn('raw.replace("T", " ")', self.users_js)

    def test_delete_button_from_fix5_is_preserved(self):
        self.assertIn('data-user-action="delete"', self.users_js)
        self.assertIn("window.confirm(", self.users_js)
        self.assertIn("await deleteUser(userId)", self.users_js)


if __name__ == "__main__":
    unittest.main()
