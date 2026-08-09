from __future__ import annotations

from pathlib import Path
import unittest


class FairValueReratingGuardContractTests(unittest.TestCase):
    def test_rerating_guard_contract_is_present(self):
        source = Path("app/backend/fair_value.py").read_text(encoding="utf-8")
        self.assertIn("def _rerating_target(", source)
        self.assertIn("annual_statement_count", source)
        self.assertIn("[CALIBRATION]", source)
        self.assertIn("convergence=0.35", source)
        self.assertNotIn("max_fair_value", source.lower())


if __name__ == "__main__":
    unittest.main()
