from pathlib import Path
import unittest
class DividendCenter4Fix3Contract(unittest.TestCase):
    def test_dedup_is_presentation_only_and_bankier_preferred(self):
        s=Path('app/services/dividend_history.py').read_text(encoding='utf-8')
        self.assertIn('_deduplicate_gpw_sources',s); self.assertIn('source_deduplication',s)
        self.assertNotIn('DELETE FROM dividend_history_external',s)
    def test_expandable_ui_still_uses_api_items(self):
        s=Path('app/frontend/dividend_center.js').read_text(encoding='utf-8')
        self.assertIn('marketHistory?.items',s); self.assertIn('Historia rok po roku',s)
