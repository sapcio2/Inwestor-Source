import unittest
from pathlib import Path

class DecisionExplainabilityContractRC180STests(unittest.TestCase):
    def test_schema_and_frontend_contract(self):
        schema=Path('app/backend/schemas.py').read_text(encoding='utf-8')
        js=Path('app/frontend/composite_decision_details.js').read_text(encoding='utf-8')
        for token in ('priority_label','queue_label','decision_summary','decision_reason','risk_summary','next_step'):
            self.assertIn(token,schema)
            self.assertIn(token,js)
        self.assertIn('Następny krok:',js)
        self.assertIn('Ryzyko:',js)

if __name__ == '__main__': unittest.main()
