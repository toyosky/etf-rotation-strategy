#!/usr/bin/env python3
"""D2.2 immutable BFQ snapshot. No modification of production or HFQ.
Tencent raw day only; volume and turnover from frozen repaired dataset retained
exactly, raw source fields separately captured. Anchor conflicts are not overwritten.
"""
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import date,timedelta
from pathlib import Path
from collections import Counter
import argparse,json,math,time,urllib.request,urllib.parse
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values,Json
import tencent_daily_sync as sync

VERSION="tencent_bfq_v1_20261229"
CUTOFF=date(2026,12,29)
def good(x):return x is not None and math.isfinite(float(x)) and float(x)>0
def valid(p):return all(good(x) for x in p) and p[1]>=max(p[0],p[2],p[3]) and p[2]<=min(p[0],p[1],p[3])
def near(a,b,rel=.001,abs_=.001):
    return good(a) and good(b) and abs(a-b)<=max(abs_,rel*max(abs(a),abs(b)))
def optional(x,scale):
    try:
        v=float(x)*scale
        return v if math.isfinite(v) and v>=0 else None
    except (ValueError,TypeError):return None

def request_page(row,start,cursor):
    err=None
    for attempt in range(3):
        for host in ("ifzq.gtimg.cn","web.ifzq.gtimg.cn"):
            try:
                param=",".join([row["tencent_symbol"],"day",start.isoformat(),cursor.isoformat(),"320",""])
                url="https://"+host+"/appstock/app/newfqkline/get?"+urllib.parse.urlencode({"param":param})
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://gu.qq.com/"})
                with urllib.request.urlopen(req,timeout=16) as resp:payload=json.load(resp)
                if payload.get("code")!=0:raise ValueError("nonzero provider code")
                raw=payload.get("data",{}).get(row["tencent_symbol"],{}).get("day")
                if not isinstance(raw,list):raise ValueError("missing BFQ day array; reject adjusted fallback")
                page={}
                for x in raw:
                    d=date.fromisoformat(x[0])
                    if d>cursor:raise ValueError("provider exceeded cursor")
                    o,c,h,l=map(float,x[1:5]);p=(o,h,l,c)
                    if not valid(p):raise ValueError("invalid provider OHLC")
                    v=optional(x[5],100) if len(x)>5 else None
                    a=optional(x[8],10000) if len(x)>8 else None
                    z=(p,v,a,host)
                    if d in page and page[d][:3]!=z[:3]:raise ValueError("conflicting duplicate date")
                    page[d]=z
                return page,host
            except Exception as e:err=e
        time.sleep(1+attempt)
    raise RuntimeError("native BFQ request failed: "+type(err).__name__+" "+str(err)[:180])
def fetch(row,start,end):
    rows={};cursor=end;pages=[]
    for _ in range(100):
        if cursor<start:break
        p,host=request_page(row,start,cursor)
        if not p:break
        lo,hi=min(p),max(p)
        pages.append({"start":str(start),"cursor":str(cursor),"earliest":str(lo),"latest":str(hi),"count":len(p),"host":host,"key":"day"})
        for d,z in p.items():
            if start<=d<=end:
                if d in rows and rows[d][:3]!=z[:3]:raise ValueError("inconsistent overlap")
                rows[d]=z
        if lo<=start:break
        nc=lo-timedelta(days=1)
        if nc>=cursor:raise ValueError("pagination did not advance")
        cursor=nc;time.sleep(.2)
    else:raise RuntimeError("page cap exceeded")
    return rows,pages

def stage(row,old,anchors,run_id,db):
    s=row["symbol"];stat={"symbol":s,"expected":len(old),"status":"error"}
    try:
        raw,pages=fetch(row,min(old),max(old))
        overlap=sorted(set(raw)&set(old));missing=sorted(set(old)-set(raw));extra=sorted(set(raw)-set(old))
        stat.update(matched=len(overlap),missing_dates=list(map(str,missing)),extra_dates=list(map(str,extra)),pages=pages)
        cnt=Counter();vals=[];conflicts=[]
        for d in overlap:
            p,pv,pa,host=raw[d];o=old[d];anchor=anchors.get(d)
            status="missing" if not good(anchor) else ("matched" if near(p[3],anchor) else "conflict")
            cnt["anchor_"+status]+=1
            if status=="conflict":conflicts.append({"date":str(d),"provider_close":p[3],"archive_close":anchor})
            if good(pv) and good(pa):
                cnt["provider_positive_liquidity"]+=1
                if not p[2]-.002<=pa/pv<=p[1]+.002:cnt["provider_vwap_outside"]+=1
            if good(o["volume"]) and good(o["amount"]):
                cnt["frozen_positive_liquidity"]+=1
                if not p[2]-.002<=o["amount"]/o["volume"]<=p[1]+.002:cnt["frozen_vwap_outside"]+=1
                if good(pv) and good(pa):
                    cnt["liquidity_overlap"]+=1
                    if not near(pv,o["volume"],.01,1) or not near(pa,o["amount"],.01,50):cnt["liquidity_disagreement"]+=1
            vals.append((VERSION,s,d,*p,pv,pa,anchor,status,host+"/appstock/app/newfqkline/get"))
        stat.update(dict(cnt));stat["anchor_conflicts"]=conflicts
        stat["status"]="complete" if not missing and not extra else "partial"
        with psycopg2.connect(db,connect_timeout=30) as conn:
            with conn.cursor() as cur:
                cur.execute("select status from research.daily_bfq_versions where version_id=%s",(VERSION,))
                if cur.fetchone()[0] not in ("building","partial"):raise RuntimeError("version not writable")
                cur.execute("delete from research.daily_bfq_rebuild where version_id=%s and symbol=%s",(VERSION,s))
                if vals:
                    # Join the original database rows directly, preserving float
                    # representation instead of round-tripping through Python.
                    q="""with inputs(version_id,symbol,date,open,high,low,close,provider_volume,provider_amount,anchor_close,anchor_status,source_ref) as (values %s)
                    insert into research.daily_bfq_rebuild(version_id,symbol,date,open,high,low,close,volume,amount,instrument_type,provider_volume,provider_amount,anchor_close,anchor_status,source_ref)
                    select i.version_id,i.symbol,i.date,i.open,i.high,i.low,i.close,o.volume,o.amount,o.instrument_type,i.provider_volume,i.provider_amount,i.anchor_close,i.anchor_status,i.source_ref
                    from inputs i join research.daily_hfq_legacy_20261229 o using(symbol,date)"""
                    template="(%s::text,%s::text,%s::date,"+",".join(["%s::double precision"]*7)+",%s::text,%s::text)"
                    execute_values(cur,q,vals,template=template,page_size=1000)
                cur.execute("""insert into research.daily_bfq_rebuild_audit(version_id,symbol,run_id,status,report) values(%s,%s,%s,%s,%s)
                on conflict(version_id,symbol) do update set run_id=excluded.run_id,status=excluded.status,report=excluded.report,checked_at=now()""",(VERSION,s,run_id,stat["status"],Json(stat)))
    except Exception as e:
        stat.update(status="error",error_type=type(e).__name__)
        if isinstance(e,(RuntimeError,ValueError)):stat["error"]=str(e)[:240]
    return stat

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--run-id",required=True);ap.add_argument("--workers",type=int,default=3);args=ap.parse_args()
    db=sync.database_url();by={};anchors={}
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select * from research.daily_hfq_legacy_20261229 order by symbol,date")
            for r in cur.fetchall():by.setdefault(r["symbol"],{})[r["date"]]=r
            cur.execute("select symbol,nav_date,market_close from public.fund_premium_history where market_close>0 and nav_date<=%s",(CUTOFF,))
            for r in cur.fetchall():anchors.setdefault(r["symbol"],{})[r["nav_date"]]=r["market_close"]
    universe={r["symbol"]:r for r in sync.load_universe(Path(__file__).with_name("tencent_daily_universe.csv"))}
    if set(by)!=set(universe):raise RuntimeError("frozen symbol set differs")
    report={"version":VERSION,"cutoff":str(CUTOFF),"run_id":args.run_id,"symbols":{}}
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(stage,universe[s],by[s],anchors.get(s,{}),args.run_id,db):s for s in sorted(by)}
        for f in as_completed(futures):
            stat=f.result();report["symbols"][futures[f]]=stat
            print("BFQ_STAGE "+json.dumps({k:v for k,v in stat.items() if k not in ("pages","missing_dates","extra_dates","anchor_conflicts")},ensure_ascii=False),flush=True)
            Path("daily-bfq-rebuild.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*),count(distinct symbol) from research.daily_bfq_rebuild where version_id=%s",(VERSION,));n,syms=cur.fetchone()
            cur.execute("""select count(*) from research.daily_bfq_rebuild n join research.daily_hfq_legacy_20261229 o using(symbol,date) where n.version_id=%s and (n.volume is distinct from o.volume or n.amount is distinct from o.amount or n.instrument_type is distinct from o.instrument_type)""",(VERSION,));mismatch=cur.fetchone()[0]
            expected=sum(map(len,by.values()))
            ok=n==expected and syms==len(by) and mismatch==0 and all(x["status"]=="complete" for x in report["symbols"].values())
            status="candidate" if ok else "partial"
            cur.execute("update research.daily_bfq_versions set status=%s,completed_at=now() where version_id=%s and status in ('building','partial')",(status,VERSION))
            cur.execute("""update research.dataset_registry set coverage_start=(select min(date) from research.daily_bfq_rebuild where version_id=%s),coverage_end=(select max(date) from research.daily_bfq_rebuild where version_id=%s),row_count=%s,symbol_count=%s,coverage_checked_at=now(),updated_at=now(),notes=%s where dataset_id='etf_daily_bfq'""",(VERSION,VERSION,n,syms,"version_id="+VERSION+"; "+status+"; source conflicts remain flagged; D2.3 pending; not production"))
    report.update(status=status,expected=expected,rows=n,symbols_count=syms,liquidity_conflicts=mismatch)
    Path("daily-bfq-rebuild.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("BFQ_FINAL "+json.dumps({k:v for k,v in report.items() if k!="symbols"}),flush=True)
    if not ok:raise SystemExit(2)
if __name__=="__main__":main()
