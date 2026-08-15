from pathlib import Path
import unittest

class TkinterTestSuiteCleanupStabilizationRC1140cFix66Tests(unittest.TestCase):
    def test_helper_registers_unittest_cleanup(self):
        text = Path("tests/tk_test_support.py").read_text(encoding="utf-8")
        self.assertIn("self.addCleanup(self.cleanup_tk)", text)
        self.assertIn("_tk_cleanup_registered", text)

    def test_gc_happens_before_root_destroy(self):
        text = Path("tests/tk_test_support.py").read_text(encoding="utf-8")
        start = text.index("def cleanup_tk")
        block = text[start:]
        self.assertLess(block.index("gc.collect()"), block.index("root.destroy()"))

    def test_cleanup_is_idempotent(self):
        text = Path("tests/tk_test_support.py").read_text(encoding="utf-8")
        self.assertIn("self.root = None", text)

if __name__ == "__main__":
    unittest.main()
