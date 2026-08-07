from pathlib import Path
import unittest

class FinancialHealthIntegrationStructureRC170h4c4Tests(unittest.TestCase):
    def test_layers_connected(self):
        internal=Path("app/api/internal.py").read_text()
        market=Path("app/backend/market_intelligence.py").read_text()
        routes=Path("app/backend/routes/market_intelligence.py").read_text()
        schemas=Path("app/backend/schemas.py").read_text()
        self.assertIn("def market_intelligence_financial_health",internal)
        self.assertIn("def financial_health_snapshot",market)
        self.assertIn('"/financial-health/{market}/{ticker}"',routes)
        self.assertIn("FinancialHealthSnapshotResponse",schemas)

if __name__=="__main__": unittest.main()
