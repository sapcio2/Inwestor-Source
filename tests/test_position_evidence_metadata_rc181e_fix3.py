from pathlib import Path
import unittest


class PositionEvidenceMetadataFix3Tests(unittest.TestCase):
    def test_metadata(self):
        text = Path("app/api/internal.py").read_text(
            encoding="utf-8"
        )

        self.assertIn(
            '"position_detection_status":',
            text,
        )
        self.assertIn(
            '"VALUED_POSITION"',
            text,
        )
        self.assertIn(
            '"position_weight_available":',
            text,
        )
        self.assertIn(
            '"VALUED_POSITIONS_AGGREGATE"',
            text,
        )
        self.assertIn(
            '"account_count":',
            text,
        )
        self.assertIn(
            '"account_types":',
            text,
        )


if __name__ == "__main__":
    unittest.main()
