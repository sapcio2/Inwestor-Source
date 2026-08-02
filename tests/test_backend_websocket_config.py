from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from app.backend.config import BackendSettings


class WebSocketSettingsTests(unittest.TestCase):
    def test_default_connection_limit(self) -> None:
        self.assertEqual(
            BackendSettings().websocket_max_connections,
            100,
        )

    def test_connection_limit_from_environment(self) -> None:
        with patch.dict(
            os.environ,
            {"INWESTOR_WEBSOCKET_MAX_CONNECTIONS": "25"},
            clear=False,
        ):
            settings = BackendSettings.from_environment()
        self.assertEqual(settings.websocket_max_connections, 25)

    def test_connection_limit_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            BackendSettings(websocket_max_connections=0).validate()

    def test_connection_limit_is_exported(self) -> None:
        data = BackendSettings(
            websocket_max_connections=15,
        ).to_dict()
        self.assertEqual(data["websocket_max_connections"], 15)
