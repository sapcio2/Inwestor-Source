from pathlib import Path
import unittest


class FairValueStabilityContractFix2Tests(unittest.TestCase):
    def test_wraps_existing_latest_fair_value(self):
        text = Path(
            "app/backend/composite_rating_service.py"
        ).read_text(encoding="utf-8")

        self.assertIn(
            "def _latest_fair_value_raw_rc181e_fix2(",
            text,
        )
        self.assertIn(
            "def _latest_fair_value(",
            text,
        )
        self.assertIn(
            "effective_confidence_score",
            text,
        )
        self.assertIn(
            "stability_status",
            text,
        )


if __name__ == "__main__":
    unittest.main()
