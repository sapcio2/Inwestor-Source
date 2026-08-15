from pathlib import Path
import unittest


class AIUserIsolationTestCompatibilityRC1140cFix61Tests(unittest.TestCase):
    def test_decision_center_fake_api_accepts_user_id(self):
        text = Path("tests/test_backend_decision_center.py").read_text(encoding="utf-8")
        start = text.index("class FakeAPI")
        end = text.find("\nclass ", start + 1)
        block = text[start:] if end < 0 else text[start:end]
        sig_start = block.index("def dashboard_snapshot")
        sig_end = block.index(":", sig_start)
        signature = block[sig_start:sig_end + 1]
        self.assertIn("user_id", signature)


if __name__ == "__main__":
    unittest.main()
