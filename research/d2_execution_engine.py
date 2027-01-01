"""D2.5 research execution engine: BFQ shares, cash, receivables, last observed mark.
Signal targets are inputs; does not feed actual holdings back into frozen signal generator.
No broker orders. No hindsight high/low used for opening fill. Opening fills are hypothetical.
"""
from dataclasses import dataclass,field
import math

def positive(x):
    return x is not None and math.isfinite(float(x)) and float(x)>0

@dataclass
class Book:
    cash:float=1.
    held:str|None=None
    shares:float=0.
    mark:float=0.
    pending:list=field(default_factory=list)
    event_log:list=field(default_factory=list)
    sides:int=0
    fees:float=0.
    def nav(self):
        return self.cash+self.shares*self.mark+sum(a for _,a in self.pending)
    def advance(self,d,quotes,actions):
        # entitlement from carried holding before execution; share conversion
        # and dividend apply to the pre-event share count.
        paid=[a for due,a in self.pending if due is not None and due<=d]
        self.cash+=sum(paid)
        self.pending=[(due,a) for due,a in self.pending if due is None or due>d]
        if self.held is None:return
        old_shares=self.shares
        events=actions.get((self.held,d),[])
        mult=math.prod(float(e.get("shares_per_old_share") or 1.) for e in events)
        for e in events:
            div=float(e.get("cash_per_old_share") or 0.)
            if div:
                value=old_shares*div;due=e.get("payment_date")
                if due is not None and due<=d:self.cash+=value
                else:self.pending.append((due,value))
                self.event_log.append({"date":str(d),"symbol":self.held,"kind":"dividend","value":value,"payment_date":str(due) if due else None})
                # Last observed raw mark adjusted when no ex-day open is available.
                self.mark=max(0.,self.mark-div)
        if mult!=1.:
            self.shares*=mult;self.mark/=mult
            self.event_log.append({"date":str(d),"symbol":self.held,"kind":"conversion","multiplier":mult})
        q=quotes.get((self.held,d))
        if q and positive(q.get("raw_open")):self.mark=float(q["raw_open"])
    def trade(self,d,target,quotes,cost=.0006,block_gap=False,policy="atomic"):
        if target==self.held:return {"status":"hold","sides":0}
        def permitted(s,side):
            if s is None:return True,None
            q=quotes.get((s,d))
            if not q or q["session_status"]!="traded_bar" or not positive(q.get("raw_open")):
                return False,(q or {}).get("session_status","unknown_no_bar")
            if block_gap and q["opening_limit_risk"]==("possible_down" if side=="sell" else "possible_up"):
                return False,"opening_gap_proxy"
            return True,None
        sell,why_sell=permitted(self.held,"sell");buy,why_buy=permitted(target,"buy")
        if not sell or (not buy and policy=="atomic"):
            return {"status":"blocked","sell_reason":why_sell,"buy_reason":why_buy,"sides":0}
        sides=0
        if self.held is not None:
            value=self.shares*self.mark;fee=value*cost
            self.cash+=value-fee;self.fees+=fee
            self.held=None;self.shares=0.;self.mark=0.;sides+=1
        if buy and target is not None and self.cash>0:
            px=float(quotes[(target,d)]["raw_open"]);fee=self.cash*cost/(1+cost)
            self.shares=(self.cash-fee)/px;self.cash=0.;self.held=target;self.mark=px
            self.fees+=fee;sides+=1
        self.sides+=sides
        return {"status":"filled_hypothetical" if buy else "sell_only_buy_blocked","sell_reason":why_sell,"buy_reason":why_buy,"sides":sides}
