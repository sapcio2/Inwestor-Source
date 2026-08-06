from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class FairValueProposalActionsWebTests(unittest.TestCase):
 def test_actions_are_present(self):
  html=(ROOT/'app/frontend/index.html').read_text();js=(ROOT/'app/frontend/market_intelligence.js').read_text();api=(ROOT/'app/frontend/api.js').read_text()
  for token in ('RC1.6.0e','mi-fv-missing','mi-fv-all'): self.assertIn(token,html)
  for token in ('Wylicz Fair Value','createBatch','failed_count','fv-model-grid'): self.assertIn(token,js)
  self.assertIn('createFairValueBatch',api)
if __name__=='__main__': unittest.main()
