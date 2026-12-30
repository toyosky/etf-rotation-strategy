#!/usr/bin/env python3
"""Recover missing turnover using exact ticker/date and independently confirmed raw trades.
Audit whole-row gaps, never insert them automatically. Do not change existing OHLC."""
import argparse,json,math
from datetime import date,timedelta
from pathlib import Path
from collections import Counter
import akshare as ak
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values
import repair_tencent_daily_liquidity as native
import tencent_daily_sync as sync

CORE=['159934','159985','161226','513100','159957','159509','513290','159529','159981','501018','513530','511380','164824','511220','513500']
def valid(b):
    return b is not None and all(native.good(x) for x in b[2:8]) and b[3]>=max(b[2],b[4],b[5]) and b[4]<=min(b[2],b[3],b[5]) and b[4]-.002<=b[7]/b[6]<=b[3]+.002
def price_agree(a,b):
    return a and b and all(native.near(a[i],b[i],rel=.001,abs_=.001) for i in range(2,6))
def trade_agree(a,b):
    # Native amount precision is 0.01*10000=100 CNY. Sina shares/amount are unrounded.
    return valid(a) and valid(b) and price_agree(a,b) and native.near(a[6],b[6],rel=.01,abs_=1) and native.near(a[7],b[7],rel=.01,abs_=50)
def read_sina(row):
    f=ak.fund_etf_hist_sina(symbol=row['tencent_symbol'])
    f=f.rename(columns={'date':'日期','open':'开盘','high':'最高','low':'最低','close':'收盘','volume':'成交量','amount':'成交额'})
    out={}
    for x in f[['日期','开盘','最高','最低','收盘','成交量','成交额']].itertuples(index=False,name=None):
        d=pd.Timestamp(x[0]).date()
        try: out[d]=(row['symbol'],d,*map(float,x[1:]),row['instrument_type'],date.today())
        except (ValueError,TypeError): continue
    return out
def fetch_years(row,days,adjust='bfq'):
    out={}
    for y in sorted({d.year for d in days}):
        ds=[d for d in days if d.year==y]
        out.update(native.fetch(row,min(ds)-timedelta(days=10),max(ds)+timedelta(days=10),adjust))
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument('--run-id',required=True);p.add_argument('--apply',action='store_true');args=p.parse_args()
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select * from public.daily_bars order by symbol,date"); rows=cur.fetchall()
            cur.execute("select symbol,nav_date,market_close from public.fund_premium_history where market_close>0")
            anchors={(r['symbol'],r['nav_date']):r['market_close'] for r in cur.fetchall()}
    by={}
    for r in rows:by.setdefault(r['symbol'],{})[r['date']]=r
    cal=sorted(set().union(*(set(by.get(s,{})) for s in CORE)))
    gaps={s:[d for d in cal if min(by[s])<=d<=max(by[s]) and d not in by[s]] for s in CORE if by.get(s)}
    report={'run_id':args.run_id,'symbols':{},'gaps':[],'residual':[]}
    for row in sync.load_universe(Path(__file__).with_name('tencent_daily_universe.csv')):
        s=row['symbol'];orig=by.get(s,{})
        targets={d:r for d,r in orig.items() if not native.good(r['volume']) or not native.good(r['amount'])}
        gd=gaps.get(s,[])
        if not targets and not gd:continue
        stat={'targets':len(targets),'applied':0,'gaps':len(gd)};report['symbols'][s]=stat
        reject=Counter();sina={};tb={};th={}
        for label,fn in [('sina',lambda:read_sina(row)),('tencent_bfq',lambda:fetch_years(row,list(targets)+gd)),('tencent_hfq',lambda:fetch_years(row,list(targets)+gd,'hfq'))]:
            try:
                v=fn();stat[label+'_rows']=len(v)
                if label=='sina':sina=v
                elif label=='tencent_bfq':tb=v
                else:th=v
            except Exception as e:stat[label+'_error']=type(e).__name__
        # Prefer exact Sina shares/CNY when both raw sources agree.
        # Check archived raw close if available; a conflicting archive is not overwritten.
        vals=[]
        for d,r in targets.items():
            a=sina.get(d);b=tb.get(d);h=th.get(d);reason=None
            if not a:reason='sina_missing'
            elif not trade_agree(a,b):reason='two_source_trade_disagreement'
            elif (s,d) in anchors and not native.near(a[5],anchors[s,d],rel=.001,abs_=.001):reason='archived_bfq_conflict'
            elif not h:reason='missing_hfq_audit'
            elif native.good(r['volume']) and not native.near(r['volume'],a[6],rel=.01,abs_=1):reason='existing_volume_conflict'
            elif native.good(r['amount']) and not native.near(r['amount'],a[7],rel=.01,abs_=1):reason='existing_amount_conflict'
            if reason:
                reject[reason]+=1;report['residual'].append({'symbol':s,'date':str(d),'reason':reason,'sina':list(a[2:8]) if a else None,'tencent':list(b[2:8]) if b else None,'anchor':anchors.get((s,d))})
                continue
            v=r['volume'] if native.good(r['volume']) else a[6];amt=r['amount'] if native.good(r['amount']) else a[7]
            vals.append((args.run_id,s,d,r['volume'],r['amount'],v,amt,r['open'],r['high'],r['low'],r['close'],a[4],a[3],h[5]))
        stat['eligible']=len(vals)
        if args.apply and vals:
            sql="""with inputs(run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,old_open,old_high,old_low,old_close,bfq_low,bfq_high,hfq_close) as (values %s), updated as (
            update public.daily_bars d set volume=i.new_volume,amount=i.new_amount from inputs i where d.symbol=i.symbol and d.date=i.date and d.volume is not distinct from i.old_volume and d.amount is not distinct from i.old_amount and d.open=i.old_open and d.high=i.old_high and d.low=i.old_low and d.close=i.old_close returning i.*)
            insert into research.daily_liquidity_repair_log (run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,source,source_bfq_low,source_bfq_high,source_hfq_close)
            select run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,'akshare_sina_tencent_crosscheck',bfq_low,bfq_high,hfq_close from updated"""
            template="(%s::text,%s::text,%s::date,"+",".join(["%s::double precision"]*11)+")"
            with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
                with conn.cursor() as cur:
                    execute_values(cur,sql,vals,template=template,page_size=500)
                    stat['applied']=cur.rowcount
            reject['concurrent_change']=len(vals)-stat['applied']
        stat['rejected']=dict(reject)
        for d in gd:
            a=sina.get(d);b=tb.get(d);h=th.get(d)
            if trade_agree(a,b):status='confirmed_traded_missing_db'
            elif valid(a) or valid(b):status='one_source_or_disagreement'
            elif a is None and b is None and 'sina_error' not in stat and 'tencent_bfq_error' not in stat and any(k<d for k in sina) and any(k>d for k in sina) and any(k<d for k in tb) and any(k>d for k in tb):status='both_sources_no_bar_suspension_candidate'
            else:status='unresolved'
            # Determine whether native HFQ matches stored neighbours; this is not a license to insert.
            neighbours=[k for k in th if k in orig and abs((k-d).days)<=10]
            matches=sum(native.price_matches(orig[k],th[k]) for k in neighbours)
            rec={'symbol':s,'date':str(d),'status':status,'sina':list(a[2:8]) if a else None,'tencent_bfq':list(b[2:8]) if b else None,'tencent_hfq':list(h[2:8]) if h else None,'hfq_neighbours':len(neighbours),'hfq_neighbours_match':matches,'premium_anchor':anchors.get((s,d))}
            report['gaps'].append(rec);print('GAP '+json.dumps(rec,ensure_ascii=False),flush=True)
        print('SUMMARY '+s+' '+json.dumps(stat,ensure_ascii=False),flush=True)
        Path('sina-liquidity-gap-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str))
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from public.daily_bars where coalesce(volume,0)<=0 or coalesce(amount,0)<=0");report['remaining']=cur.fetchone()[0]
    Path('sina-liquidity-gap-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str))
    print('FINAL '+json.dumps({'remaining':report['remaining'],'gap_count':len(report['gaps']),'gap_status':dict(Counter(r['status'] for r in report['gaps']))}),flush=True)
if __name__=='__main__':main()
