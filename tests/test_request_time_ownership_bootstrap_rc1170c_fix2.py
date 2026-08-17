import inspect
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from app.api.internal import InwestorAPI


class RequestTimeOwnershipBootstrapRC1170cFix2Tests(unittest.TestCase):
    def test_constructor_exposes_backward_compatible_ownership_switch(self):
        signature = inspect.signature(InwestorAPI.__init__)
        parameter = signature.parameters["initialize_ownership"]
        self.assertIs(parameter.default, True)

    def test_request_time_instance_can_skip_ownership_bootstrap(self):
        connection = sqlite3.connect(":memory:")
        try:
            with (
                patch("app.api.internal._ensure_multi_user_data_ownership") as ownership,
                patch("app.api.internal.PendingOrderService"),
                patch("app.api.internal.IdentityService"),
            ):
                api = InwestorAPI(
                    connection,
                    initialize_schema=False,
                    initialize_ownership=False,
                )
                ownership.assert_not_called()
                self.assertIs(api.connection, connection)
        finally:
            connection.close()

    def test_legacy_explicit_instance_keeps_ownership_bootstrap_by_default(self):
        connection = sqlite3.connect(":memory:")
        try:
            with (
                patch("app.api.internal._ensure_multi_user_data_ownership") as ownership,
                patch("app.api.internal.PendingOrderService"),
                patch("app.api.internal.IdentityService"),
            ):
                InwestorAPI(
                    connection,
                    initialize_schema=False,
                )
                ownership.assert_called_once_with(connection)
        finally:
            connection.close()

    def test_web_factory_explicitly_disables_request_time_bootstrap(self):
        source = Path("app/backend/application.py").read_text(encoding="utf-8")
        self.assertIn(
            "initialize_schema=False, initialize_ownership=False",
            source,
        )

    def test_canonical_migration_still_runs_ownership_bootstrap(self):
        source = Path("app/database/migrations.py").read_text(encoding="utf-8")
        self.assertGreaterEqual(
            source.count("_ensure_multi_user_data_ownership(connection)"),
            1,
        )


if __name__ == "__main__":
    unittest.main()
