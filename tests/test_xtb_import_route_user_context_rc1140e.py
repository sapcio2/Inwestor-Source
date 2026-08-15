from pathlib import Path
import unittest


class XTBImportRouteUserContextRC1140eTests(unittest.TestCase):
    def test_write_endpoint_passes_current_user(self):
        text = Path("app/backend/routes/xtb_import.py").read_text(encoding="utf-8")
        start = text.index("def import_xtb_report(")
        block = text[start:]
        self.assertIn("get_current_identity", block)
        self.assertIn('user_id=int(identity.user["id"])', block)

    def test_preview_stays_read_only(self):
        text = Path("app/backend/routes/xtb_import.py").read_text(encoding="utf-8")
        start = text.index("def preview_xtb_report(")
        end = text.index("@router.post(", start)
        block = text[start:end]
        self.assertIn("xtb_import_preview", block)
        self.assertNotIn("xtb_import_file", block)

    def test_internal_api_forwards_user_id(self):
        text = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = text.index("    def xtb_import_file(")
        end = text.index("\n    def ", start + 5)
        block = text[start:end]
        self.assertIn("user_id: int | None = None", block)
        self.assertIn("user_id=user_id", block)


if __name__ == "__main__":
    unittest.main()
