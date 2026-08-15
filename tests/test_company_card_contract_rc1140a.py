from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class CompanyCardContractRC1140aTests(unittest.TestCase):
    def test_backend_wiring(self):
        app=(ROOT/'app/backend/application.py').read_text(); internal=(ROOT/'app/api/internal.py').read_text(); deps=(ROOT/'app/backend/dependencies.py').read_text(); route=(ROOT/'app/backend/routes/company_card.py').read_text()
        self.assertIn('company_card_router',app); self.assertIn('company_card_history',internal); self.assertIn('company_card_history',deps); self.assertIn('prefix="/api/v1/company-card"',route)
    def test_web_contract(self):
        html=(ROOT/'app/frontend/index.html').read_text(); js=(ROOT/'app/frontend/company_card.js').read_text()
        self.assertIn('data-view-target="company-card-view"',html); self.assertIn('id="company-card-view"',html)
        for m in ['["1w","1T"]','["1m","1M"]','["3m","3M"]','["6m","6M"]','["1y","1R"]','["3y","3R"]','["5y","5R"]','["max","MAX"]']: self.assertIn(m,js)
        self.assertIn('company-price-svg',js); self.assertIn('EMA20',js); self.assertIn('RSI14',js)
