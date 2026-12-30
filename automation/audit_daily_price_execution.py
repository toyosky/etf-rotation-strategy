#!/usr/bin/env python3
"""Read-only audit of historical pricing precision and missing-open execution.
Uses unchanged frozen research code. Writes a JSON report only."""
import json,sys,math
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import psycopg2
from sqlalchemy import create_engine
import build_live_forward as live
from full_market_ols_storage import load_daily_bars,build_features,calc_ols_arrays,_db_url
from repair_tencent_daily_liquidity import fetch,good
from tencent_daily_sync import database_url,load_universe

END=pd.Timestamp('2026-12-25')
START=pd.Timestamp('2015-01-23')
CASH='511220'
COST=0.0006
def symbol(x):return None if pd.isna(x) else str(x)
def price(op,d,s):
    if s is None:return 1.
    if d not in op.index or s not in op.columns:return None
    v=op.at[d,s];return float(v) if pd.notna(v) and np.isfinite(v) and v>0 else None
def metrics(rets):
    a=np.asarray(rets,float);nav=np.r_[1.,np.cumprod(1+a)]
    return {'n':len(a),'cagr':float(nav[-1]**(250/len(a))-1),'mdd':float((nav/np.maximum.accumulate(nav)-1).min()),'nav':float(nav[-1])}
def audit_path(path,op,gross):
    # Same target signal path, compare valuation/execution only. Start cash at first execution.
    q=path[(path.signal_date>=START)&(path.return_end_date<=END)].copy()
    legacy=live.s8m.attach_returns(q,gross,COST)
    held=None;mark=1.;nav=1.;prevnav=1.;events=[];ret=[];skipped=[];sw=0
    # Explicit policy: defer whole switch if incumbent or desired asset has no valid open;
    # re-evaluate newest signal each market day. Carry last observed mark until next trade.
    # This is not a claim that an open price guarantees a fill (limits/liquidity not tested).
    for i,r in enumerate(q.itertuples(index=False)):
        d=r.execution_date;t=symbol(r.target);p=price(op,d,held);newp=price(op,d,t)
        if held is not None and p is not None:
            nav*=p/mark;mark=p
        if t!=held:
            if p is None or newp is None:
                events.append({'date':str(d.date()),'signal':str(r.signal_date.date()),'held':held,'desired':t,'sell_blocked':p is None,'buy_blocked':newp is None})
            else:
                nav*=1-COST*live.s8m.side_count(held,t);held=t;mark=newp;sw+=1
        if t is not None and (price(op,d,t) is None or price(op,r.return_end_date,t) is None):
            skipped.append({'signal':str(r.signal_date.date()),'execution':str(d.date()),'end':str(r.return_end_date.date()),'target':t,'legacy_net':float(legacy.iloc[i].net_ret),'actual_held':held,'open_missing':price(op,d,t) is None,'end_missing':price(op,r.return_end_date,t) is None})
        endp=price(op,r.return_end_date,held)
        # Mark-to-last: if end unavailable, leave last observed open unchanged; next available realizes jump.
        endnav=nav*(endp/mark if endp is not None and held is not None else 1.)
        ret.append(endnav/prevnav-1);prevnav=endnav
    return {'legacy':metrics(legacy.net_ret),'stateful':metrics(ret),'legacy_switches':int((q.target.fillna('CASH')!=q.target.fillna('CASH').shift()).sum()),'actual_switches':sw,'invalid_target_intervals':skipped,'blocked_switches':events,'policy':'atomic defer and reevaluate next signal; last available open mark; no premium/minute/limit fill checks'}

def price_sensitivity(bars,anchors):
    # Compare 26-observation OLS with BFQ prices only in windows with stable HFQ/BFQ scale.
    # This is a precision/price sensitivity diagnostic, not a corrected total-return series.
    z=bars.merge(anchors,on=['symbol','date'],how='left')
    results={}
    for s,g in z.groupby('symbol'):
        g=g.sort_values('date').reset_index(drop=True)
        a=g.close.to_numpy(float);b=g.market_close.to_numpy(float)
        A=calc_ols_arrays(a);B=calc_ols_arrays(b)
        ratio=a/b
        maxr=pd.Series(ratio).rolling(26,min_periods=26).max().to_numpy()
        minr=pd.Series(ratio).rolling(26,min_periods=26).min().to_numpy()
        # Exclude windows spanning large factor change; minor cash distributions can remain.
        stable=np.isfinite(maxr)&np.isfinite(minr)&(minr>0)&(maxr/minr<=1.025)&np.isfinite(A['score'])&np.isfinite(B['score'])
        da=pd.Series(a).pct_change(fill_method=None).rolling(3,min_periods=3).min().to_numpy()<-.03
        db=pd.Series(b).pct_change(fill_method=None).rolling(3,min_periods=3).min().to_numpy()<-.03
        n=int(stable.sum())
        results[s]={'n':n,'positive_score_diff':int(((A['score']>0)!=(B['score']>0))[stable].sum()),'r2_ge_half_diff':int(((A['r2']>=.5)!=(B['r2']>=.5))[stable].sum()),'d2_diff':int((da!=db)[stable].sum()),'score_abs_diff_median':float(np.median(abs(A['score'][stable]-B['score'][stable]))) if n else None}
    return results

def main():
    eng=create_engine(_db_url(database_url()),pool_pre_ping=True)
    bars=load_daily_bars(eng);bars['symbol']=bars.symbol.astype(str);bars=bars[bars.date<=END].copy()
    anchors=pd.read_sql_query("select symbol,nav_date date,market_close from public.fund_premium_history where market_close>0",eng,parse_dates=['date'])
    feat=build_features(bars);fi=feat.set_index(['date','symbol']).sort_index()
    cal,score,r2,slope,close,op,gross,ret=live.build_wides(bars,feat);cal=pd.DatetimeIndex(cal)
    rawscore=live.s8m.raw_score_wide(feat,cal,list(score.columns.astype(str)))
    report={'period':[str(START.date()),str(END.date())],'pricing_sensitivity':price_sensitivity(bars,anchors),'variants':{}}
    # Live universe contains bank, historical frozen universe excludes it.
    for name,risk in [('frozen13',tuple(x for x in live.s8m.MAIN_RISK if x!='512800')),('live14',tuple(live.s8m.MAIN_RISK))]:
        live.s8m.MAIN_RISK=risk;live.s8m.MAIN_MEMBERS=tuple(sorted(risk+(CASH,)));live.s8q.RISK=risk
        raw=live.raw_all(cal,score)
        prof=live.v1lib.build_needed_profiles(bars,set(risk))
        pm=prof.set_index(['date','symbol'])['resistance_pct252'].to_dict()
        v1,_=live.s8m.build_v1_targets(raw,score,rawscore.diff(),pm,live.s8m.MAIN_MEMBERS,live.s8m.MAIN_THRESHOLD)
        labels=live.s8q.fixed_strategy_labels(cal,score,gross,feat,bars)
        mp=live.s8q.build_map_panel(cal,score,feat,labels)
        path=live.variants(v1,mp,rawscore,fi)['baseline']
        report['variants'][name]=audit_path(path,op,gross)
        print('EXECUTION '+name+' '+json.dumps(report['variants'][name],ensure_ascii=False),flush=True)
    print('PRECISION '+json.dumps(report['pricing_sensitivity'],ensure_ascii=False),flush=True)
    Path('daily-price-execution-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':main()
