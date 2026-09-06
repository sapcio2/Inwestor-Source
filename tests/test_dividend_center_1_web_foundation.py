from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class DividendCenter1WebFoundationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.index=(ROOT/'app/frontend/index.html').read_text(encoding='utf-8'); cls.perf=(ROOT/'app/frontend/portfolio_performance.js').read_text(encoding='utf-8'); cls.css=(ROOT/'app/frontend/styles.css').read_text(encoding='utf-8'); cls.js=(ROOT/'app/frontend/dividend_center.js').read_text(encoding='utf-8')
 def test_button_panel(self):
  self.assertIn('data-portfolio-subview="dividends">Dywidendy</button>',self.index); self.assertIn('id="portfolio-dividend-center-panel"',self.index)
 def test_switch(self):
  self.assertIn('const dividends = target === "dividends";',self.perf); self.assertIn('portfolio-dividend-center-panel',self.perf); self.assertIn('if (dividends) this.loadDividendCenter();',self.perf)
 def test_lazy(self): self.assertIn('import("./dividend_center.js")',self.perf)
 def test_readonly(self):
  self.assertIn('/api/v1/transactions/dividends?limit=500',self.js); self.assertIn('/api/v1/portfolio',self.js); self.assertNotIn('method: "POST"',self.js); self.assertNotIn('method: "DELETE"',self.js)
 def test_modes(self):
  for v in ('upcoming','payments','companies'): self.assertIn(f'data-dividend-center-mode="{v}"',self.index); self.assertIn(f'data-dividend-center-panel="{v}"',self.index)
 def test_xtb_fields(self):
  for f in ('gross','tax','net','rate_per_share','shares_estimated'): self.assertIn(f'i.{f}',self.js)
 def test_no_guess(self): self.assertIn('Brak potwierdzonych przyszłych dywidend GPW',self.js)
 def test_css(self): self.assertIn('Dividend Center 1 — Web Foundation',self.css)
if __name__=='__main__': unittest.main()
