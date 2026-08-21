import unittest
from app.backend.decision_center import _normalize_item

class T(unittest.TestCase):
    def test_buy_blocked(self):
        x=_normalize_item({'ticker':'1AT','recommendation':'BUY','investment_action':'BUY','score':81,'confidence':100,'risk':'LOW','hard_financial_risk':True,'priority_action':'AVOID'},1)
        self.assertEqual(x['recommendation'],'HOLD'); self.assertEqual(x['investment_action'],'HOLD'); self.assertEqual(x['risk'],'HIGH')
        self.assertEqual(x['final_guidance'],'NIE DOKUPUJ — WYMAGANA ANALIZA RYZYKA FINANSOWEGO')
    def test_avoid_blocks(self):
        x=_normalize_item({'ticker':'ABC','recommendation':'BUY','investment_action':'BUY','score':80,'risk':'LOW','priority_action':'AVOID'},1)
        self.assertEqual(x['recommendation'],'HOLD')
    def test_no_auto_sell(self):
        x=_normalize_item({'ticker':'ABC','recommendation':'BUY','investment_action':'BUY','score':80,'hard_financial_risk':True},1)
        self.assertNotEqual(x['recommendation'],'SELL'); self.assertNotEqual(x['investment_action'],'SELL')
    def test_clean_buy_unchanged(self):
        x=_normalize_item({'ticker':'ABC','recommendation':'BUY','investment_action':'BUY','score':80,'risk':'LOW','priority_action':'TOP_PICK'},1)
        self.assertEqual(x['recommendation'],'BUY'); self.assertEqual(x['investment_action'],'BUY')
    def test_existing_sell_preserved(self):
        x=_normalize_item({'ticker':'ABC','recommendation':'SELL','investment_action':'SELL','score':25,'risk':'HIGH','hard_financial_risk':True},1)
        self.assertEqual(x['recommendation'],'SELL'); self.assertEqual(x['investment_action'],'SELL')
