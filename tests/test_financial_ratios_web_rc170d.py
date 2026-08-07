from pathlib import Path
import unittest
class FinancialRatiosWebRC170dTests(unittest.TestCase):
    def test_web_contract(self):
        html=Path('app/frontend/index.html').read_text(); app=Path('app/frontend/app.js').read_text(); api=Path('app/frontend/api.js').read_text(); module=Path('app/frontend/financial_statements.js').read_text()
        self.assertIn('RC1.7.0g',html); self.assertIn('financial-ratios-body',html); self.assertIn('ROIC',html); self.assertIn('version: "RC1.7.0g"',app); self.assertIn('/financial-ratios/',api); self.assertIn('renderRatios',module)
    def test_backend_and_provider_contract(self):
        routes=Path('app/backend/routes/market_intelligence.py').read_text(); schemas=Path('app/backend/schemas.py').read_text(); provider=Path('app/backend/financial_statement_provider.py').read_text()
        self.assertIn('"/financial-ratios/{market}/{ticker}/latest"',routes); self.assertIn('"/financial-ratios/universe"',routes); self.assertIn('FinancialRatioItemResponse',schemas)
        for metric in ('CurrentAssets','CurrentLiabilities','TotalDebt','PretaxIncome','TaxProvision'): self.assertIn(metric,provider)
if __name__ == '__main__': unittest.main()
