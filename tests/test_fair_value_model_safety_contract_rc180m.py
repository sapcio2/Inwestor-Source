from pathlib import Path
import unittest


class FairValueModelSafetyContractRC180mTests(unittest.TestCase):
    def test_safety_is_confined_to_fair_value_engine(self):
        source=Path('app/backend/fair_value.py').read_text(encoding='utf-8')
        self.assertIn('_apply_model_safety',source)
        self.assertIn('[SAFETY]',source)
        self.assertNotIn('pending_orders',source)
        self.assertNotIn('submit_order',source)
        self.assertNotIn('execute_order',source)

    def test_extreme_fcf_and_model_disagreement_guards_exist(self):
        source=Path('app/backend/fair_value.py').read_text(encoding='utf-8')
        self.assertIn('fcf_yield>0.25',source)
        self.assertIn('anchor_median*3.0',source)
        self.assertIn('anchor_median*4.0',source)
        self.assertIn('fallbacku do całego rynku',source)


if __name__=='__main__':
    unittest.main()
