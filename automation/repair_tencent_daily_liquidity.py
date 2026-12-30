#!/usr/bin/env python3
"""Repair missing historical liquidity only; never overwrite valid OHLC or insert gaps.
Uses native Tencent BFQ/HFQ with backward pagination and independent BFQ anchors.
Default audit-only; --apply writes only rows passing all gates with transactional log.
"""
import argparse
from datetime import date, timedelta
import json
import math
from pathlib import Path
from collections import Counter

import psycopg2
from psycopg2.extras import RealDictCursor, execute_values
import tencent_daily_sync as sync

def good(x):
    return x is not None and math.isfinite(float(x)) and float(x)>0

def near(a,b,rel=.01,abs_=0):
    return good(a) and good(b) and abs(float(a)-float(b))<=max(abs_,rel*max(abs(float(a)),abs(float(b))))

def fetch(row,start,end,adjustment):
    # Tencent native endpoint returns up to count bars ending at requested date,
    # sometimes earlier than start. Advance from the actual earliest date.
    import urllib.parse, urllib.request, time
    symbol=row["tencent_symbol"]
    result={}
    cursor=end
    while cursor>=start:
        last_error=None
        for host in ("ifzq.gtimg.cn","web.ifzq.gtimg.cn"):
            try:
                param=",".join([symbol,"day",start.isoformat(),cursor.isoformat(),"320","hfq" if adjustment=="hfq" else ""])
                url="https://"+host+"/appstock/app/newfqkline/get?"+urllib.parse.urlencode({"param":param})
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://gu.qq.com/"})
                with urllib.request.urlopen(req,timeout=20) as resp:
                    payload=json.load(resp)
                if payload.get("code")!=0: raise ValueError("Tencent API code "+str(payload.get("code")))
                block=payload.get("data",{}).get(symbol,{})
                raw=block.get("hfqday",block.get("day",[])) if adjustment=="hfq" else block.get("day",[])
                if not isinstance(raw,list): raise ValueError("Unexpected rows")
                page={}
                for x in raw:
                    if len(x)<6: raise ValueError("Short K-line row")
                    d=date.fromisoformat(x[0])
                    if d>cursor: continue
                    # Tencent lots and CNY 10,000. Amount column must pass
                    # unadjusted VWAP and known historical overlap checks.
                    o,c,h,l,v=map(float,x[1:6])
                    try: amount=float(x[8])*10000
                    except (IndexError,TypeError,ValueError): amount=0.0
                    if not all(good(y) for y in (o,c,h,l)) or h<max(o,c,l) or l>min(o,c,h):
                        raise ValueError("Invalid OHLC")
                    page[d]=(row["symbol"],d,o,h,l,c,v*100,amount,row["instrument_type"],date.today())
                last_error=None
                break
            except Exception as exc:
                last_error=exc
        if last_error: raise RuntimeError("Tencent native request: "+str(last_error)[:200])
        if not page: break
        earliest=min(page)
        print(symbol,adjustment,"requested",start,cursor,"returned",len(page),earliest,max(page),flush=True)
        result.update({d:b for d,b in page.items() if start<=d<=end})
        if earliest<=start: break
        next_cursor=earliest-timedelta(days=1)
        if next_cursor>=cursor: raise RuntimeError("Pagination did not advance")
        cursor=next_cursor
        time.sleep(.15)
    return result

def valid_pair(b,h):
    if not b or not h or not all(good(x) for x in (*b[2:8],*h[2:6])):
        return False
    # BFQ volume in shares, amount CNY. Check independently of adjusted OHLC.
    avg=b[7]/b[6]
    if not b[4]-.002<=avg<=b[3]+.002:
        return False
    if good(h[6]) and not near(b[6],h[6]):
        return False
    if good(h[7]) and not near(b[7],h[7]):
        return False
    return True

def price_matches(old,h):
    return all(near(old[k],h[i],rel=.001,abs_=.001) for k,i in [('open',2),('high',3),('low',4),('close',5)])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--apply',action='store_true')
    ap.add_argument('--run-id',required=True)
    ap.add_argument('--summary',type=Path,default=Path('daily-liquidity-repair-summary.json'))
    ap.add_argument('--symbols',nargs='*')
    args=ap.parse_args()
    report={"run_id":args.run_id,"apply":args.apply,"source":"tencent_native_newfqkline","symbols":{}}
    universe=sync.load_universe(Path(__file__).with_name('tencent_daily_universe.csv'))
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select * from public.daily_bars order by symbol,date")
            data=cur.fetchall()
            cur.execute("select symbol,nav_date,market_close from public.fund_premium_history where market_close>0")
            anchors={(r['symbol'],r['nav_date']):r['market_close'] for r in cur.fetchall()}
    by={}
    for r in data: by.setdefault(r['symbol'],{})[r['date']]=r
    for row in universe:
        s=row['symbol']
        if args.symbols and s not in args.symbols: continue
        orig=by.get(s,{})
        targets={d:r for d,r in orig.items() if not good(r['volume']) or not good(r['amount'])}
        if not targets: continue
        stat=report["symbols"][s]={"targets":len(targets),"eligible":0,"applied":0,"rejected":{}}
        rejected=Counter()
        try:
            # Extend to nearby positive-volume/amount observations for source-unit checks.
            start=min(targets)-timedelta(days=60)
            end=min(max(orig),max(targets)+timedelta(days=365))
            bfq,hfq={},{}
            while start<=end:
                stop=min(start+timedelta(days=364),end)
                bfq.update(fetch(row,start,stop,'bfq'))
                hfq.update(fetch(row,start,stop,'hfq'))
                start=stop+timedelta(days=1)
            overlap=[(r,bfq[d],hfq[d]) for d,r in orig.items() if d in bfq and d in hfq and good(r['volume']) and good(r['amount']) and valid_pair(bfq[d],hfq[d]) ]
            agree=sum(near(r['volume'],b[6]) and near(r['amount'],b[7]) for r,b,h in overlap)
            anchor_rows=[(b,anchors[(s,d)]) for d,b in bfq.items() if (s,d) in anchors]
            anchor_agree=sum(near(b[5],p,rel=.001,abs_=.001) for b,p in anchor_rows)
            stat.update(overlap=len(overlap),overlap_agree=agree,bfq_rows=len(bfq),hfq_rows=len(hfq),bfq_anchors=len(anchor_rows),bfq_anchor_agree=anchor_agree)
            # No need for HFQ equality when BFQ anchors verify the ticker/date and price basis.
            # Missing anchor rows are treated separately, never inferred from NAV.
            if len(overlap)<10 or agree/len(overlap)<.95:
                rejected['source_unit_gate']=len(targets)
            else:
                eligible=[]
                for d,r in targets.items():
                    b,h=bfq.get(d),hfq.get(d)
                    if not valid_pair(b,h): rejected['missing_or_invalid_provider_pair']+=1;continue
                    anchor=anchors.get((s,d))
                    anchor_ok=anchor is not None and near(b[5],anchor,rel=.001,abs_=.001)
                    if anchor is not None and not anchor_ok: rejected['bfq_anchor_conflict']+=1;continue
                    if not anchor_ok and not price_matches(r,h): rejected['no_matching_price_anchor']+=1;continue
                    if good(r['volume']) and not near(r['volume'],b[6]): rejected['existing_volume_conflict']+=1;continue
                    if good(r['amount']) and not near(r['amount'],b[7]): rejected['existing_amount_conflict']+=1;continue
                    eligible.append((d,r,b,h))
                stat['eligible']=len(eligible)
                if args.apply and eligible:
                    applied=0
                    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
                        with conn.cursor() as cur:
                            values=[]
                            for d,r,b,h in eligible:
                                v=r['volume'] if good(r['volume']) else b[6]
                                a=r['amount'] if good(r['amount']) else b[7]
                                values.append((args.run_id,s,d,r['volume'],r['amount'],v,a,r['open'],r['high'],r['low'],r['close'],b[4],b[3],h[5]))
                            sql="""with inputs(run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,old_open,old_high,old_low,old_close,bfq_low,bfq_high,hfq_close) as (values %s),
                            updated as (
                              update public.daily_bars d set volume=i.new_volume, amount=i.new_amount
                              from inputs i where d.symbol=i.symbol and d.date=i.date
                              and d.volume is not distinct from i.old_volume and d.amount is not distinct from i.old_amount
                              and d.open=i.old_open and d.high=i.old_high and d.low=i.old_low and d.close=i.old_close
                              returning i.*
                            )
                            insert into research.daily_liquidity_repair_log
                            (run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,source,source_bfq_low,source_bfq_high,source_hfq_close)
                            select run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,'tencent_native_newfqkline',bfq_low,bfq_high,hfq_close from updated"""
                            template="(%s::text,%s::text,%s::date,"+",".join(["%s::double precision"]*11)+")"
                            for off in range(0,len(values),500):
                                chunk=values[off:off+500]
                                execute_values(cur,sql,chunk,template=template,page_size=500)
                                applied+=cur.rowcount
                                rejected['concurrent_change']+=len(chunk)-cur.rowcount
                    stat['applied']=applied
        except Exception as exc:
            stat['error_type']=type(exc).__name__
            if isinstance(exc,(RuntimeError,ValueError)): stat['error_detail']=str(exc)[:300]
            # Never log connection strings or subprocess output with credentials.
        stat['rejected']=dict(rejected)
        args.summary.write_text(json.dumps(report,ensure_ascii=False,indent=2))
        print(s,json.dumps(stat,ensure_ascii=False),flush=True)
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from public.daily_bars where coalesce(volume,0)<=0 or coalesce(amount,0)<=0")
            report['remaining_invalid']=cur.fetchone()[0]
    report['status']='PARTIAL' if report['remaining_invalid'] else 'COMPLETE'
    args.summary.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if args.apply and report["remaining_invalid"]:
        raise SystemExit(2)

if __name__=='__main__':
    main()
