import unittest
from app.data.watchlist_groups.wig20 import WIG20

class T(unittest.TestCase):
    def test_wig20_unique_20(self):
        tickers=[c.ticker for c in WIG20.companies]
        self.assertEqual(len(tickers),20)
        self.assertEqual(len(set(tickers)),20)

    def test_modivo_mdv(self):
        data={c.ticker:c.name for c in WIG20.companies}
        self.assertNotIn("CCC",data)
        self.assertEqual(data.get("MDV"),"Modivo")

if __name__=="__main__":
    unittest.main()
