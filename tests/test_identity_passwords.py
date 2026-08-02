import unittest

from app.core.services.identity import PasswordHasher, PasswordPolicyError


class PasswordHasherTests(unittest.TestCase):
    def test_hash_is_salted_and_verifiable(self):
        first = PasswordHasher.hash_password("BezpieczneHaslo123")
        second = PasswordHasher.hash_password("BezpieczneHaslo123")
        self.assertNotEqual(first, second)
        self.assertTrue(
            PasswordHasher.verify_password("BezpieczneHaslo123", first)
        )
        self.assertFalse(
            PasswordHasher.verify_password("Nieprawidlowe123", first)
        )
        self.assertNotIn("BezpieczneHaslo123", first)

    def test_invalid_encoded_hash_is_safe(self):
        self.assertFalse(
            PasswordHasher.verify_password("BezpieczneHaslo123", "invalid")
        )

    def test_password_policy(self):
        invalid = (
            "krotkie1A",
            "samemalelitery123",
            "SAMEWIELKIE123",
            "BezCyfryHaslo",
            " SpacjaHaslo123",
        )
        for password in invalid:
            with self.subTest(password=password):
                with self.assertRaises(PasswordPolicyError):
                    PasswordHasher.hash_password(password)


if __name__ == "__main__":
    unittest.main()
