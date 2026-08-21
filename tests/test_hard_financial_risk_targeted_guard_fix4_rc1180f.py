from pathlib import Path
import unittest

class T(unittest.TestCase):
    def helper(self):
        s=Path('app/api/internal.py').read_text(encoding='utf-8')
        a=s.index('def _rc1180f_enrich_decision_items_with_composite_guard(')
        b=s.index('class InwestorAPI:',a)
        return s[a:b]
    def test_targeted(self):
        h=self.helper()
        self.assertIn('prioritize_composite_rating_universe(',h)
        self.assertIn('targets,',h)
        self.assertNotIn('api.composite_rating_priorities(',h)
        self.assertNotIn('load_composite_rating_targets(',h)
        self.assertNotIn('limit=500',h)
    def test_read_only(self):
        h=self.helper()
        for x in ('persist_and_compare_decision_snapshot','record_decision_recheck','.commit(','INSERT ','UPDATE ','DELETE '):
            self.assertNotIn(x,h)
    def test_after_scope(self):
        s=Path('app/api/internal.py').read_text(encoding='utf-8')
        a=s.index('    def dashboard_snapshot('); b=s.index('\n    def ',a+5); m=s[a:b]
        self.assertLess(m.index('scoped = scope_dashboard_snapshot('),m.index('scoped = _rc1180f_enrich_decision_items_with_composite_guard('))
        self.assertLess(m.index('scoped = _rc1180f_enrich_decision_items_with_composite_guard('),m.index('return scoped'))
