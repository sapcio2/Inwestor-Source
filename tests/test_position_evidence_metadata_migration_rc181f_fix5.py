from pathlib import Path
import unittest


class PositionEvidenceMetadataMigrationFix5Tests(unittest.TestCase):
    def test_old_owned_weight_unknown_contract_is_removed(self):
        text = Path(
            "tests/test_position_evidence_metadata_rc181e_fix3.py"
        ).read_text(encoding="utf-8")

        self.assertNotIn(
            '"OWNED_WEIGHT_UNKNOWN"',
            text,
        )
        self.assertIn(
            '"VALUED_POSITIONS_AGGREGATE"',
            text,
        )
        self.assertIn(
            '"VALUED_POSITION"',
            text,
        )


if __name__ == "__main__":
    unittest.main()
