from pathlib import Path
import unittest

class T(unittest.TestCase):
    def test_contract(self):
        s=Path('app/api/internal.py').read_text(encoding='utf-8')
        a=s.index('def _rc1180f_enrich_decision_items_with_composite_guard('); b=s.index('class InwestorAPI:',a); h=s[a:b]
        self.assertIn('prioritize_composite_rating_universe(',h)
        self.assertNotIn('composite_rating_priorities(',h)
        self.assertNotIn('load_composite_rating_targets(',h)
