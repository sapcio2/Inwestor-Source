import unittest
from pathlib import Path


class AutomationFailureRecoveryUXRC1130iTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("app/frontend/automation.js").read_text()

    def test_failure_diagnostics_are_visible(self):
        for token in ("failed_count", "scheduledError", "Problemy auto-refresh"):
            self.assertIn(token, self.source)

    def test_recovery_hint_is_visible(self):
        self.assertIn("function automationRecoveryHint", self.source)
        self.assertIn("Odzyskanie", self.source)
        self.assertIn("Sprawdź komunikat błędu", self.source)

    def test_partial_refresh_has_safe_next_step(self):
        self.assertIn("kolejny slot spróbuje ponownie", self.source)
        self.assertIn('status === "PARTIAL"', self.source)

    def test_success_does_not_raise_alarm(self):
        self.assertIn("Nie wymaga działania.", self.source)


if __name__ == "__main__":
    unittest.main()
