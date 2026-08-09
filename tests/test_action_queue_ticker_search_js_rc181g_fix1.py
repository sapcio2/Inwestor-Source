from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_js(self):
        j=Path('app/frontend/app.js').read_text()
        for x in ['function normalizeCompositeTicker(value)','async function loadCompositeDecisionDetailsFromSearch()','function initCompositeActionQueueTickerSearch()','await loadCompositeDecisionDetails(market, ticker)','initCompositeActionQueueTickerSearch();']: self.assertIn(x,j)
        self.assertIn('composite-action-queue-limit")?.value || 25',j)
