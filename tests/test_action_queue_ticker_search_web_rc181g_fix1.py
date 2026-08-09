from pathlib import Path
import unittest
class T(unittest.TestCase):
    def test_html(self):
        h=Path('app/frontend/index.html').read_text()
        for x in ['composite-action-queue-search-market','composite-action-queue-search-ticker','composite-action-queue-search-submit','composite-action-queue-search-status']: self.assertIn(x,h)
        s=h[h.index('id="composite-action-queue-limit"'):][:600]
        for x in ['value="10"','value="15"','value="25" selected','value="50"','value="100"']: self.assertIn(x,s)
