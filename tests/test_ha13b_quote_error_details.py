from pathlib import Path
import unittest

class HA13bContractTests(unittest.TestCase):
    def test_persistence_contract(self):
        text=Path('app/backend/market_data.py').read_text(encoding='utf-8')
        self.assertIn('failed_details', text)
        self.assertIn('json.dumps', text)
    def test_freshness_contract(self):
        text=Path('app/api/internal.py').read_text(encoding='utf-8')
        self.assertIn('failed_items', text)
        self.assertIn('details_expression', text)
    def test_ha_contract(self):
        schema=Path('app/backend/schemas.py').read_text(encoding='utf-8')
        route=Path('app/backend/routes/home_assistant.py').read_text(encoding='utf-8')
        self.assertIn('failed_items: list[str]', schema)
        self.assertIn('failed_items=', route)
    def test_manifest(self):
        text=Path('integrations/home_assistant/custom_components/inwestor/manifest.json').read_text(encoding='utf-8')
        self.assertIn('"version": "0.3.13"', text)
if __name__=='__main__': unittest.main()
