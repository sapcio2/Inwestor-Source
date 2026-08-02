from __future__ import annotations

import unittest

from app.services.profile_manager import (
    analyze_profile_migration,
    migration_steps,
)


class ProfileMigrationDetectionTests(unittest.TestCase):
    def test_same_schema_requires_no_migration(self):
        result = analyze_profile_migration(
            {"database_schema_version": 407},
            target_schema_version=407,
        )
        self.assertTrue(result["compatible"])
        self.assertFalse(result["migration_required"])
        self.assertEqual(result["direction"], "current")
        self.assertEqual(result["steps"], [])

    def test_older_schema_requires_forward_migration(self):
        result = analyze_profile_migration(
            {"database_schema_version": 403},
            target_schema_version=407,
        )
        self.assertTrue(result["compatible"])
        self.assertTrue(result["migration_required"])
        self.assertEqual(result["direction"], "upgrade")
        self.assertEqual(
            result["steps"],
            [
                {"from": 403, "to": 404},
                {"from": 404, "to": 405},
                {"from": 405, "to": 406},
                {"from": 406, "to": 407},
            ],
        )

    def test_newer_schema_is_rejected(self):
        result = analyze_profile_migration(
            {"database_schema_version": 410},
            target_schema_version=407,
        )
        self.assertFalse(result["compatible"])
        self.assertFalse(result["migration_required"])
        self.assertEqual(result["direction"], "downgrade")
        self.assertEqual(result["steps"], [])
        self.assertIn("nowszą wersję", result["reason"])

    def test_missing_schema_is_reported_as_unknown(self):
        result = analyze_profile_migration(
            {},
            target_schema_version=407,
        )
        self.assertFalse(result["compatible"])
        self.assertEqual(result["direction"], "unknown")
        self.assertIn("wersji schematu", result["reason"])

    def test_invalid_schema_value_is_reported_as_unknown(self):
        result = analyze_profile_migration(
            {"database_schema_version": "invalid"},
            target_schema_version=407,
        )
        self.assertFalse(result["compatible"])
        self.assertEqual(result["direction"], "unknown")

    def test_zero_schema_can_be_allowed_for_legacy_profile(self):
        result = analyze_profile_migration(
            {"database_schema_version": 0},
            target_schema_version=3,
            allow_legacy_zero=True,
        )
        self.assertTrue(result["compatible"])
        self.assertTrue(result["migration_required"])
        self.assertEqual(
            result["steps"],
            [
                {"from": 0, "to": 1},
                {"from": 1, "to": 2},
                {"from": 2, "to": 3},
            ],
        )

    def test_zero_schema_is_rejected_by_default(self):
        result = analyze_profile_migration(
            {"database_schema_version": 0},
            target_schema_version=407,
        )
        self.assertFalse(result["compatible"])
        self.assertEqual(result["direction"], "unknown")

    def test_migration_steps_are_empty_for_equal_versions(self):
        self.assertEqual(
            migration_steps(407, 407),
            [],
        )

    def test_migration_steps_reject_reverse_direction(self):
        with self.assertRaisesRegex(
            ValueError,
            "wstecz",
        ):
            migration_steps(407, 403)

    def test_migration_steps_build_contiguous_path(self):
        self.assertEqual(
            migration_steps(401, 404),
            [
                {"from": 401, "to": 402},
                {"from": 402, "to": 403},
                {"from": 403, "to": 404},
            ],
        )


if __name__ == "__main__":
    unittest.main()
