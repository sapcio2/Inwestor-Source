from pathlib import Path
import unittest


class T(unittest.TestCase):
    def _helper_block(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index(
            "def _rc1180f_enrich_decision_items_with_composite_guard("
        )
        end = source.index("class InwestorAPI:", start)
        return source[start:end]

    def test_enrichment(self):
        block = self._helper_block()
        self.assertIn("prioritize_composite_rating_universe(", block)
        self.assertIn('item["priority_action"]', block)
        self.assertNotIn("api.composite_rating_decision_details(", block)

    def test_read_only(self):
        block = self._helper_block()
        for token in (
            "persist_and_compare_decision_snapshot",
            "record_decision_recheck",
            ".commit(",
            "INSERT ",
            "UPDATE ",
            "DELETE ",
        ):
            self.assertNotIn(token, block)

    def test_enrichment_runs_after_user_scope(self):
        source = Path("app/api/internal.py").read_text(encoding="utf-8")
        start = source.index("    def dashboard_snapshot(")
        end = source.index("\n    def ", start + 5)
        block = source[start:end]
        scope_pos = block.index("scoped = scope_dashboard_snapshot(")
        enrich_pos = block.index(
            "scoped = _rc1180f_enrich_decision_items_with_composite_guard("
        )
        return_pos = block.index("return scoped")
        self.assertLess(scope_pos, enrich_pos)
        self.assertLess(enrich_pos, return_pos)


if __name__ == "__main__":
    unittest.main()
