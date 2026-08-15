from pathlib import Path
import unittest


class AttentionEngineUserContextCompatibilityRC1140cFix63Tests(unittest.TestCase):
    def test_attention_route_keeps_no_force_refresh_and_current_user(self):
        text = Path("app/backend/routes/decision_center.py").read_text(encoding="utf-8")
        start = text.index("def get_attention_brief(")
        end = text.find("\n@router.", start)
        block = text[start:] if end < 0 else text[start:end]

        self.assertIn("dashboard_snapshot(", block)
        self.assertIn("force_refresh=False", block)
        self.assertIn('user_id=int(identity.user["id"])', block)


if __name__ == "__main__":
    unittest.main()
