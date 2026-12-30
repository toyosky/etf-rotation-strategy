import unittest
from datetime import date
from repair_tencent_daily_liquidity import valid_pair, price_matches, good
class TestRepair(unittest.TestCase):
    def test_good(self):
        for x in (None,0,-1,float('nan'),float('inf')): self.assertFalse(good(x))
    def test_units(self):
        b=('501018',date(2017,1,3),1.,1.1,.9,1.,10000.,10000.,'LOF',date.today())
        self.assertTrue(valid_pair(b,b))
        self.assertFalse(valid_pair(b[:7]+(1000000.,)+b[8:],b))
        h=b[:6]+(0.,0.)+b[8:]
        self.assertTrue(valid_pair(b,h))
    def test_price_conflict(self):
        h=('501018',date(2017,1,3),1.,1.1,.9,1.,10000.,10000.,'LOF',date.today())
        self.assertTrue(price_matches(dict(open=1,high=1.1,low=.9,close=1),h))
        self.assertFalse(price_matches(dict(open=1,high=1.1,low=.9,close=1.2),h))
if __name__=='__main__': unittest.main()
