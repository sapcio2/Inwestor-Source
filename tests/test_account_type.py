import unittest

from app.core.services.account_type import (
    AccountType,
    normalize_account_type,
)


class AccountTypeTests(unittest.TestCase):
    def test_known_types(self):
        self.assertEqual(
            normalize_account_type("ZWYKŁY"),
            AccountType.ORDINARY,
        )
        self.assertEqual(
            normalize_account_type("ZWYKLY"),
            AccountType.ORDINARY,
        )
        self.assertEqual(
            normalize_account_type("IKE"),
            AccountType.IKE,
        )

    def test_default(self):
        self.assertEqual(
            normalize_account_type(None),
            AccountType.ORDINARY,
        )
        self.assertEqual(
            normalize_account_type(""),
            AccountType.ORDINARY,
        )

    def test_unknown(self):
        self.assertEqual(
            normalize_account_type("ABC"),
            AccountType.ORDINARY,
        )


if __name__ == "__main__":
    unittest.main()
