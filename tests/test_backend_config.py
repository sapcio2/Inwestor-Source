import os
import unittest
from unittest.mock import patch

from app.backend.config import (
    BackendSettings,
)


class BackendSettingsTests(
    unittest.TestCase
):
    def test_defaults_are_local_and_safe(self):
        settings = BackendSettings()

        self.assertEqual(
            settings.host,
            "127.0.0.1",
        )
        self.assertEqual(
            settings.port,
            8000,
        )
        self.assertFalse(
            settings.reload,
        )

    def test_environment_is_loaded(self):
        environment = {
            "INWESTOR_BACKEND_HOST": (
                "0.0.0.0"
            ),
            "INWESTOR_BACKEND_PORT": (
                "8123"
            ),
            "INWESTOR_BACKEND_RELOAD": (
                "true"
            ),
            "INWESTOR_BACKEND_LOG_LEVEL": (
                "debug"
            ),
        }

        with patch.dict(
            os.environ,
            environment,
            clear=False,
        ):
            settings = (
                BackendSettings
                .from_environment()
            )

        self.assertEqual(
            settings.host,
            "0.0.0.0",
        )
        self.assertEqual(
            settings.port,
            8123,
        )
        self.assertTrue(
            settings.reload,
        )
        self.assertEqual(
            settings.log_level,
            "debug",
        )

    def test_invalid_port_is_rejected(self):
        with self.assertRaises(
            ValueError
        ):
            BackendSettings(
                port=70000
            ).validate()


if __name__ == "__main__":
    unittest.main()
