import unittest
from app.importers.xtb import TRADE_RE

class XTBCommentFormatFix1Tests(unittest.TestCase):
    def check(self, comment, action, qty, order_qty, price, ticker=None):
        m = TRADE_RE.search(comment)
        self.assertIsNotNone(m, comment)
        self.assertEqual(m.group("action").upper(), action)
        self.assertEqual(m.group("qty"), qty)
        self.assertEqual(m.group("order_qty"), order_qty)
        self.assertEqual(m.group("price"), price)
        self.assertEqual(m.groupdict().get("comment_ticker"), ticker)

    def test_legacy_full(self):
        self.check("OPEN BUY 50 @ 34.500", "OPEN", "50", None, "34.500")
    def test_legacy_partial(self):
        self.check("OPEN BUY 42/50 @ 34.380", "OPEN", "42", "50", "34.380")
    def test_new_full(self):
        self.check("OPEN BUY VOT.PL 100 @ 46.15", "OPEN", "100", None, "46.15", "VOT.PL")
    def test_new_partial(self):
        self.check("OPEN BUY DNP.PL 42/50 @ 34.380", "OPEN", "42", "50", "34.380", "DNP.PL")
    def test_new_close(self):
        self.check("CLOSE BUY OPM.PL 52/2200 @ 5.75", "CLOSE", "52", "2200", "5.75", "OPM.PL")
    def test_us(self):
        self.check("OPEN BUY NVDA.US 1 @ 219.07", "OPEN", "1", None, "219.07", "NVDA.US")

if __name__ == "__main__":
    unittest.main()
