#!/usr/bin/env python3
"""Independent Eastmoney BFQ verification for unresolved Tencent liquidity records.
Never replace existing positive fields or OHLC. No estimated turnover."""
import argparse,json,urllib.request,urllib.parse,time,math
from datetime import date,timedelta
from pathlib import Path
from collections import Counter
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values
import repair_tencent_daily_liquidity as native
import tencent_daily_sync as sync

def fetch_em(row,start,end):
    secid=("1." if row["tencent_symbol"].startswith("sh") else "0.")+row["symbol"]
    params={"secid":secid,"klt":"101","fqt":"0","beg":start.strftime("%Y%m%d"),"end":end.strftime("%Y%m%d"),"lmt":"1000","fields1":"f1,f2,f3,f4,f5,f6","fields2":"f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"}
    error=None
    for host in ("push2his.eastmoney.com","33.push2his.eastmoney.com"):
        try:
            req=urllib.request.Request("https://"+host+"/api/qt/stock/kline/get?"+urllib.parse.urlencode(params),headers={"User-Agent":"Mozilla/5.0","Referer":"https://quote.eastmoney.com/"})
            with urllib.request.urlopen(req,timeout=12) as resp: p=json.load(resp)
            block=p.get("data") or {}
            if str(block.get("code",""))!=row["symbol"]: raise ValueError("missing/wrong symbol in Eastmoney")
            out={}
            for line in block.get("klines",[]):
                x=line.split(","); d=date.fromisoformat(x[0]);o,c,h,l,v,a=map(float,x[1:7])
                if start<=d<=end:out[d]=(row["symbol"],d,o,h,l,c,v*100,a,row["instrument_type"],date.today())
            print(row["symbol"],"Eastmoney",start,end,"rows",len(out),flush=True)
            return out
        except Exception as e:error=e
    raise RuntimeError("Eastmoney request failed: "+str(error)[:180])

def valid(b):
    if not b or not all(native.good(x) for x in b[2:8]):return False
    return b[4]-.002<=b[7]/b[6]<=b[3]+.002 and b[3]>=max(b[2],b[4],b[5]) and b[4]<=min(b[2],b[3],b[5])

def agree(b,e):
    return valid(b) and valid(e) and all(native.near(b[i],e[i],rel=.001,abs_=.001) for i in range(2,6)) and native.near(b[6],e[6]) and native.near(b[7],e[7])

def main():
    p=argparse.ArgumentParser();p.add_argument("--run-id",required=True);p.add_argument("--apply",action="store_true");args=p.parse_args()
    report={"run_id":args.run_id,"symbols":{}}
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select * from public.daily_bars where coalesce(volume,0)<=0 or coalesce(amount,0)<=0 order by symbol,date")
            targets=cur.fetchall()
            cur.execute("select symbol,nav_date,market_close from public.fund_premium_history where market_close>0")
            anchors={(r["symbol"],r["nav_date"]):r["market_close"] for r in cur.fetchall()}
    for row in sync.load_universe(Path(__file__).with_name("tencent_daily_universe.csv")):
        s=row["symbol"]; ts=[r for r in targets if r["symbol"]==s]
        if not ts:continue
        stat={"targets":len(ts),"applied":0};report["symbols"][s]=stat;reject=Counter()
        try:
            t,e,h={},{},{}
            start=min(r["date"] for r in ts); end=max(r["date"] for r in ts)
            while start<=end:
                stop=min(start+timedelta(days=364),end)
                t.update(native.fetch(row,start,stop,"bfq"));h.update(native.fetch(row,start,stop,"hfq"))
                try:e.update(fetch_em(row,start,stop))
                except Exception as exc:stat.setdefault("em_errors",[]).append(str(exc)[:200])
                start=stop+timedelta(days=1)
            vals=[]
            for r in ts:
                d=r["date"];b=t.get(d);other=e.get(d);hfq=h.get(d)
                if not agree(b,other):reject["no_independent_agreement"]+=1;continue
                anchor=anchors.get((s,d))
                if anchor is not None and not native.near(b[5],anchor,rel=.001,abs_=.001):reject["archived_bfq_conflict"]+=1;continue
                if not hfq:reject["missing_hfq_audit"]+=1;continue
                if native.good(r["volume"]) and not native.near(r["volume"],b[6]):reject["existing_volume_conflict"]+=1;continue
                if native.good(r["amount"]) and not native.near(r["amount"],b[7]):reject["existing_amount_conflict"]+=1;continue
                v=r["volume"] if native.good(r["volume"]) else b[6]; a=r["amount"] if native.good(r["amount"]) else b[7]
                vals.append((args.run_id,s,d,r["volume"],r["amount"],v,a,r["open"],r["high"],r["low"],r["close"],b[4],b[3],hfq[5]))
            stat["eligible"]=len(vals);stat["tencent_rows"]=len(t);stat["eastmoney_rows"]=len(e)
            if args.apply and vals:
                sql="""with inputs(run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,old_open,old_high,old_low,old_close,bfq_low,bfq_high,hfq_close) as (values %s), updated as (
                update public.daily_bars d set volume=i.new_volume,amount=i.new_amount from inputs i where d.symbol=i.symbol and d.date=i.date and d.volume is not distinct from i.old_volume and d.amount is not distinct from i.old_amount and d.open=i.old_open and d.high=i.old_high and d.low=i.old_low and d.close=i.old_close returning i.*)
                insert into research.daily_liquidity_repair_log (run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,source,source_bfq_low,source_bfq_high,source_hfq_close)
                select run_id,symbol,date,old_volume,old_amount,new_volume,new_amount,'tencent_native_eastmoney_crosscheck',bfq_low,bfq_high,hfq_close from updated"""
                template="(%s::text,%s::text,%s::date,"+",".join(["%s::double precision"]*11)+")"
                with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
                    with conn.cursor() as cur:
                        for off in range(0,len(vals),500):
                            chunk=vals[off:off+500];execute_values(cur,sql,chunk,template=template,page_size=500)
                            stat["applied"]+=cur.rowcount;reject["concurrent_change"]+=len(chunk)-cur.rowcount
        except Exception as exc:
            stat["error_type"]=type(exc).__name__
            if isinstance(exc,(RuntimeError,ValueError)):stat["error"]=str(exc)[:200]
        stat["rejected"]=dict(reject); print(s,json.dumps(stat,ensure_ascii=False),flush=True)
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*) from public.daily_bars where coalesce(volume,0)<=0 or coalesce(amount,0)<=0");report["remaining_invalid"]=cur.fetchone()[0]
    Path("daily-liquidity-crosscheck.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False),flush=True)
    if report["remaining_invalid"]:raise SystemExit(2)
if __name__=="__main__":main()
