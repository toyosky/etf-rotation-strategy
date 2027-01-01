import unittest
from datetime import date
from d2_execution_engine import Book
D=lambda x:date.fromisoformat(x)
d1,d2,d3=map(D,["2020-01-02","2020-01-03","2020-01-06"])
def q(p,status="traded_bar",gap="no_large_gap_observed"):return {"raw_open":p,"session_status":status,"opening_limit_risk":gap}
class EngineTest(unittest.TestCase):
    def test_hold_halt_reopen(self):
        b=Book();quotes={("A",d1):q(10),("A",d2):q(None,"confirmed_full_day_halt"),("A",d3):q(8),("B",d2):q(4)}
        b.trade(d1,"A",quotes,0);b.advance(d2,quotes,{})
        self.assertEqual(b.trade(d2,"B",quotes,0)["status"],"blocked");self.assertEqual(b.held,"A");self.assertAlmostEqual(b.nav(),1)
        b.advance(d3,quotes,{});self.assertAlmostEqual(b.nav(),.8)
    def test_split_no_mechanical_loss(self):
        b=Book();quotes={("A",d1):q(10),("A",d2):q(2)}
        b.trade(d1,"A",quotes,0);b.advance(d2,quotes,{("A",d2):[{"shares_per_old_share":5}]})
        self.assertAlmostEqual(b.nav(),1);self.assertAlmostEqual(b.shares,.5)
    def test_dividend_entitlement_and_payment(self):
        b=Book();quotes={("A",d1):q(10),("A",d2):q(9),("B",d2):q(1)}
        b.trade(d1,"A",quotes,0);b.advance(d2,quotes,{("A",d2):[{"cash_per_old_share":1,"payment_date":d3}]})
        self.assertAlmostEqual(b.nav(),1);self.assertEqual(b.cash,0)
        b.trade(d2,"B",quotes,0);self.assertAlmostEqual(b.nav(),1);self.assertAlmostEqual(b.shares,.9)
        b.advance(d3,quotes,{});self.assertAlmostEqual(b.cash,.1);self.assertAlmostEqual(b.nav(),1)
    def test_buy_on_ex_day_has_no_entitlement(self):
        b=Book();quotes={("A",d2):q(9)}
        b.advance(d2,quotes,{("A",d2):[{"cash_per_old_share":1,"payment_date":d3}]})
        b.trade(d2,"A",quotes,0);self.assertEqual(b.pending,[])
    def test_gap_proxy_and_sell_first(self):
        b=Book();quotes={("A",d1):q(10),("A",d2):q(10),("B",d2):q(10,gap="possible_up")}
        b.trade(d1,"A",quotes,0);b.advance(d2,quotes,{})
        self.assertEqual(b.trade(d2,"B",quotes,0,True)["status"],"blocked")
        self.assertEqual(b.trade(d2,"B",quotes,0,True,"sell_first")["status"],"sell_only_buy_blocked")
        self.assertAlmostEqual(b.cash,1);self.assertIsNone(b.held)
    def test_cost(self):
        b=Book();quotes={("A",d1):q(10),("A",d2):q(10)}
        b.trade(d1,"A",quotes,.0006);b.advance(d2,quotes,{})
        b.trade(d2,None,quotes,.0006);self.assertAlmostEqual(b.nav(),(1-.0006)/(1+.0006))
if __name__=="__main__":unittest.main()
