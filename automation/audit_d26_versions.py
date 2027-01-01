#!/usr/bin/env python3
"""D2.6 frozen signal-path contrasts, raw-price stateful research execution.
No parameter search; no claim of full live strategy or PIT-certified history.
"""
import json,sys,math
from pathlib import Path
from collections import Counter
import numpy as np,pandas as pd
from sqlalchemy import create_engine
import build_live_forward as live
from full_market_ols_storage import build_features,_db_url
from tencent_daily_sync import database_url
from d2_execution_engine import Book
START=pd.Timestamp("2015-01-23");END=pd.Timestamp("2026-12-25");COST=.0006

def norm(v):return None if pd.isna(v) else str(v)
def metrics(r):
    r=np.array(r,dtype=float);nav=np.r_[1.,np.cumprod(1+r)];sd=r.std(ddof=1) if len(r)>1 else 0
    return dict(n=len(r),cagr=float(nav[-1]**(250/len(r))-1),mdd=float((nav/np.maximum.accumulate(nav)-1).min()),nav=float(nav[-1]),sharpe=float(r.mean()/sd*np.sqrt(250)) if sd>0 else None)
def summarize(r,dates):
    return {"full":metrics(r),"years":{str(y):metrics([v for v,d in zip(r,dates) if d.year==y]) for y in sorted({d.year for d in dates})}}
def path_for(bars):
    f=build_features(bars);fi=f.set_index(["date","symbol"]).sort_index()
    cal,score,r2,slope,close,op,gross,ret=live.build_wides(bars,f);cal=pd.DatetimeIndex(cal)
    rawscore=live.s8m.raw_score_wide(f,cal,list(score.columns.astype(str)))
    raw=live.raw_all(cal,score);prof=live.v1lib.build_needed_profiles(bars,set(live.s8m.MAIN_RISK))
    v1,events=live.s8m.build_v1_targets(raw,score,rawscore.diff(),prof.set_index(["date","symbol"])["resistance_pct252"].to_dict(),live.s8m.MAIN_MEMBERS,live.s8m.MAIN_THRESHOLD)
    # Labels are merged into map but not used by frozen routing; explicit drop of
    # forward labels by passing only a date-key frame, verified route uses breadth/gap.
    mp=live.s8q.build_map_panel(cal,score,f,pd.DataFrame({"signal_date":cal}))
    p=live.variants(v1,mp,rawscore,fi)["baseline"]
    mask=(p.signal_date>=START)&(p.return_end_date<=END)
    return p[mask].copy(),gross,mp
def legacy(p,gross):
    p=p.copy()
    # Common start cash for all variants; no inherited cost or holdings.
    sides=[];prev=None
    for x in p.target:
        t=norm(x);sides.append(live.s8m.side_count(prev,t));prev=t
    p["sides"]=sides;q=live.s8m.attach_returns(p,gross,COST)
    ret=q.net_ret.tolist();dates=[x.date() for x in q.return_end_date]
    return {**summarize(ret,dates),"sides":sum(sides),"switches":sum(x>0 for x in sides)},pd.DataFrame({"date":dates,"return":ret,"target":[norm(x) for x in q.target]})
def execute(p,quotes,actions,block_gap=False,policy="atomic"):
    b=Book();out=[];logs=[];previous=1.;last=None;counts=Counter()
    for r in p.itertuples(index=False):
        d=r.execution_date.date();e=r.return_end_date.date();target=norm(r.target)
        if last is not None and d!=last:raise RuntimeError("noncontiguous timeline")
        if last is None:b.advance(d,quotes,actions)
        info=b.trade(d,target,quotes,COST,block_gap,policy)
        counts[info["status"]]+=1
        if info["status"] in ("blocked","sell_only_buy_blocked"):
            logs.append({"date":str(d),"target":target,"held":b.held,**info})
        b.advance(e,quotes,actions)
        nav=b.nav()
        if not math.isfinite(nav) or nav<=0:raise RuntimeError("bad NAV")
        out.append({"date":e,"return":nav/previous-1,"target":target,"held":b.held,"cash":b.cash,"receivable":sum(x[1] for x in b.pending),"nav":nav})
        previous=nav;last=e
    df=pd.DataFrame(out)
    return {**summarize(df["return"].tolist(),df.date.tolist()),"sides":b.sides,"fees_nav_units":b.fees,"trade_status":dict(counts),"blocked":logs,"event_log":b.event_log,"terminal_receivable":sum(x[1] for x in b.pending)},df
def read(eng,q):
    z=pd.read_sql_query(q,eng,parse_dates=["date"])
    z["symbol"]=z.symbol.astype(str);z=z[z.date<=END].copy()
    for k in ("open","high","low","close","volume","amount"):z[k]=pd.to_numeric(z[k],errors="coerce")
    # Preserve missing legacy fields as zero only for explicit legacy-compatible
    # diagnostics (not inferred trades). Candidate unresolved flags remain separately recorded.
    z[["volume","amount"]]=z[["volume","amount"]].fillna(0.)
    return z
def main():
    eng=create_engine(_db_url(database_url()),pool_pre_ping=True)
    legacybars=read(eng,"select symbol,date,open,high,low,close,volume,amount from research.daily_hfq_legacy_20261229")
    hfq=read(eng,"select symbol,date,open,high,low,close,volume,amount from research.daily_hfq_rebuild where version_id='tencent_hfq_v2_20261229'")
    hliq=read(eng,"select h.symbol,h.date,h.open,h.high,h.low,h.close,l.volume,l.amount from research.daily_hfq_rebuild h join research.daily_liquidity_v2 l using(symbol,date) where h.version_id='tencent_hfq_v2_20261229' and l.version_id='liq_20270101_v2'")
    tr=read(eng,"select t.symbol,t.date,t.open,t.high,t.low,t.close,l.volume,l.amount from research.daily_tr_rebuild t join research.daily_liquidity_v2 l using(symbol,date) where t.version_id='tr_20270101_v1' and l.version_id='liq_20270101_v2'")
    assert all(len(a)==len(legacybars) for a in (hfq,hliq,tr))
    q=pd.read_sql_query("select * from research.daily_trading_status where version_id='status_20270101_v1'",eng)
    quotes={(x["symbol"],x["date"]):x for x in q.to_dict("records")}
    a=pd.read_sql_query("select * from research.corporate_actions where version_id='actions_20270101_v1'",eng)
    actions={}
    for r in a.to_dict("records"):
        for k in ("cash_per_old_share","shares_per_old_share","payment_date"):
            if pd.isna(r[k]):r[k]=None
        actions.setdefault((r["symbol"],r["effective_date"]),[]).append(r)
    # Frozen13 and live14 have separate signal paths. Parameters not refit.
    live_risk=tuple(live.s8m.MAIN_RISK)
    report={"period":[str(START.date()),str(END.date())],"universe_results":{},"limitations":["same fixed model path, actual executed holding not fed back to signal generator","fractional shares, 6bp per side, hypothetical open fill; no minute 09:35, no historical PIT premium, no price-limit reference or order book, no C2/intraday filter replay","cash dividends held as receivables until payment; cash is not auto-reinvested while unchanged holding","TR events provisional, unresolved gold/510300 and unknown announcement vintage; unresolved liquidity retained, not certified","opening gap 9.8% sensitivity only, not exchange limit rules; atomic or sell-first","no parameter tuning; same date range and common cash start"]}
    all_frames=[]
    for universe,risk in [("frozen13",tuple(x for x in live_risk if x!="512800")),("live14",live_risk)]:
        live.s8m.MAIN_RISK=risk;live.s8m.MAIN_MEMBERS=tuple(sorted(risk+(live.CASH,)));live.s8q.RISK=risk
        variants={};paths={};maps={}
        for name,bars in [("legacy",legacybars),("hfq",hfq),("hfq_liq",hliq),("tr_liq",tr)]:
            p,g,mp=path_for(bars);paths[name]=p;maps[name]=mp
            if name=="legacy":
                m,frame=legacy(p,g);variants["A_legacy_engine"]=m;frame["variant"]="A_legacy_engine";frame["universe"]=universe;all_frames.append(frame)
            key={"legacy":"B_old_signals_bfq","hfq":"C_hfq_precision","hfq_liq":"D_liquidity_v2","tr_liq":"E_tr_liquidity"}[name]
            m,frame=execute(p,quotes,actions);variants[key]=m;frame["variant"]=key;frame["universe"]=universe;all_frames.append(frame)
        for name,policy in [("F_tr_gap_atomic","atomic"),("G_tr_gap_sell_first","sell_first")]:
            m,frame=execute(paths["tr_liq"],quotes,actions,True,policy);variants[name]=m;frame["variant"]=name;frame["universe"]=universe;all_frames.append(frame)
        diffs={}
        for left,right in [("legacy","hfq"),("hfq","hfq_liq"),("hfq_liq","tr_liq"),("legacy","tr_liq")]:
            x=paths[left].merge(paths[right],on="signal_date",suffixes=("_a","_b"))
            assert len(x)==len(paths[left])==len(paths[right])
            ma=maps[left][["signal_date","quadrant_511220","breadth_511220"]];mb=maps[right][["signal_date","quadrant_511220","breadth_511220"]]
            z=ma.merge(mb,on="signal_date",suffixes=("_a","_b"));z=z[z.signal_date.between(START,END)]
            diffs[left+"__"+right]={"sessions":len(x),"target_changes":int((x.target_a.fillna("CASH")!=x.target_b.fillna("CASH")).sum()),"void_status_changes":int(((z.quadrant_511220_a=="DEFENSIVE_VOID")!=(z.quadrant_511220_b=="DEFENSIVE_VOID")).sum()),"breadth_changes":int((z.breadth_511220_a.fillna(-1)!=z.breadth_511220_b.fillna(-1)).sum())}
        report["universe_results"][universe]={"risk_members":list(risk),"variants":variants,"signal_diffs":diffs}
        print("D26 "+json.dumps({"universe":universe,"variants":{k:{"full":v["full"],"sides":v["sides"],"trade_status":v.get("trade_status")} for k,v in variants.items()},"signal_diffs":diffs},ensure_ascii=False),flush=True)
    Path("d26-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    pd.concat(all_frames,ignore_index=True).to_csv("d26-daily.csv",index=False)
if __name__=="__main__":main()
