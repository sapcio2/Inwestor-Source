import unittest
from unittest.mock import patch

from deployment.backend_cli import main


class BackendCliTests(
    unittest.TestCase
):
    def test_check_returns_zero(self):
        with patch("builtins.print"):
            code = main(["--check"])

        self.assertEqual(code, 0)

    def test_invalid_port_returns_one(self):
        with patch("sys.stderr"):
            code = main(
                [
                    "--check",
                    "--port",
                    "70000",
                ]
            )

        self.assertEqual(code, 1)

    @patch(
        "deployment.backend_cli.uvicorn.run"
    )
    def test_server_arguments_are_forwarded(
        self,
        run,
    ):
        code = main(
            [
                "--host",
                "0.0.0.0",
                "--port",
                "8123",
                "--log-level",
                "debug",
            ]
        )

        self.assertEqual(code, 0)
        run.assert_called_once_with(
            "app.backend.application:app",
            host="0.0.0.0",
            port=8123,
            reload=False,
            log_level="debug",
        )


if __name__ == "__main__":
    unittest.main()
