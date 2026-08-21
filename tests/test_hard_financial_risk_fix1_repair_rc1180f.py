from pathlib import Path
import unittest
from app.backend.decision_center import _normalize_item

class T(unittest.TestCase):
    def test_clean_buy_stays_buy(self):
        x=_normalize_item({'ticker':'ABC','recommendation':'BUY','investment_action':'BUY','score':80,'risk':'LOW','priority_action':'TOP_PICK'},1)
        self.assertEqual(x['recommendation'],'BUY'); self.assertEqual(x['investment_action'],'BUY'); self.assertEqual(x['risk'],'LOW')

    def test_avoid_veto(self):
        x=_normalize_item({'ticker':'1AT','recommendation':'BUY','investment_action':'BUY','score':81,'confidence':100,'risk':'LOW','priority_action':'AVOID'},1)
        self.assertEqual(x['recommendation'],'HOLD'); self.assertEqual(x['investment_action'],'HOLD'); self.assertEqual(x['risk'],'HIGH')
        self.assertEqual(x['final_guidance'],'NIE DOKUPUJ — WYMAGANA ANALIZA RYZYKA FINANSOWEGO')
        self.assertNotEqual(x['recommendation'],'SELL')

    def test_read_only_enrichment(self):
        s=Path('app/api/internal.py').read_text(encoding='utf-8')
        a=s.index('def _rc1180f_enrich_decision_items_with_composite_guard('); b=s.index('class InwestorAPI:',a); block=s[a:b]
        self.assertIn('prioritize_composite_rating_universe(',block)
        for token in ('api.composite_rating_decision_details(', 'persist_and_compare_decision_snapshot', '.commit(', 'INSERT ', 'UPDATE ', 'DELETE '):
            self.assertNotIn(token,block)

    def test_enrichment_after_scope(self):
        s=Path('app/api/internal.py').read_text(encoding='utf-8')
        a=s.index('    def dashboard_snapshot('); b=s.index('\n    def ',a+5); block=s[a:b]
        self.assertLess(block.index('scoped = scope_dashboard_snapshot('), block.index('scoped = _rc1180f_enrich_decision_items_with_composite_guard('))
        self.assertLess(block.index('scoped = _rc1180f_enrich_decision_items_with_composite_guard('), block.index('return scoped'))
