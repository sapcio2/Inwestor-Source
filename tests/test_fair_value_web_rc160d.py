from pathlib import Path
import unittest
class FairValueWebTests(unittest.TestCase):
 def test_view_and_module(self):
  base=Path(__file__).resolve().parents[1]/'app/frontend';html=(base/'index.html').read_text();js=(base/'fair_value.js').read_text();app=(base/'app.js').read_text()
  for token in ('RC1.6.0d','fair-value-view','fv-items-body'):self.assertIn(token,html)
  self.assertIn('FairValueView',js);self.assertIn('reviewFairValueProposal',app)
if __name__=='__main__':unittest.main()
