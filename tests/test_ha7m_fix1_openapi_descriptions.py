from __future__ import annotations

import unittest

from app.backend.application import create_app


class HA7mFix1OpenApiDescriptionsTests(unittest.TestCase):
    def test_ha7m_mutating_operations_have_descriptions(self):
        schema = create_app().openapi()
        operations = (
            ("/api/v1/watchlist/user-groups", "post"),
            ("/api/v1/watchlist/user-groups/{group_name}", "patch"),
            ("/api/v1/watchlist/user-groups/{group_name}", "delete"),
            ("/api/v1/watchlist/{market}/{ticker}/group", "put"),
        )
        for path, method in operations:
            with self.subTest(path=path, method=method):
                operation = schema["paths"][path][method]
                self.assertTrue(str(operation.get("description") or "").strip())


if __name__ == "__main__":
    unittest.main()
