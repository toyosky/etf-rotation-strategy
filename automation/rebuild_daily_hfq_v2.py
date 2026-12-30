#!/usr/bin/env python3
"""D2.1: stage a complete, versioned native Tencent HFQ snapshot.
Never write public.daily_bars. Never synthesize dates or replace repaired liquidity.
The provider OHLC is retained separately from selected research OHLC.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date,timedelta
from pathlib import Path
from collections import Counter
import argparse,json,math,statistics,time,urllib.request,urllib.parse
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values,Json
import tencent_daily_sync as sync

VERSION="tencent_hfq_v2_20261229"
CUTOFF=date(2026,12,29)
FIELDS=("open","high","low","close")
TICK=.001

def finite_positive(p):return math.isfinite(p) and p>0
def valid(p):return all(finite_positive(v) for v in p) and p[1]>=max(p[0],p[2],p[3]) and p[2]<=min(p[0],p[1],p[3])
def grid(x,scale):return abs(x*scale-round(x*scale))<1e-7
def choose(old,new):
    # Preserve finer-than-provider existing precision only when all OHLC agree
    # within the provider's rounding interval. Never preserve unrelated prices.
    finer=any(not grid(x,1000) and grid(y,1000) for x,y in zip(old,new))
    if finer and all(abs(x-y)<=TICK/2+1e-8 for x,y in zip(old,new)):
        return old,"preserved_finer_legacy"
    return new,"provider_hfq"

def request_page(row,start,cursor):
    err=None
    for attempt in range(3):
        for host in ("ifzq.gtimg.cn","web.ifzq.gtimg.cn"):
            try:
                param=",".join([row["tencent_symbol"],"day",start.isoformat(),cursor.isoformat(),"320","hfq"])
                url="https://"+host+"/appstock/app/newfqkline/get?"+urllib.parse.urlencode({"param":param})
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://gu.qq.com/"})
                with urllib.request.urlopen(req,timeout=16) as response: payload=json.load(response)
                if payload.get("code")!=0:raise ValueError("nonzero provider code")
                block=payload.get("data",{}).get(row["tencent_symbol"],{})
                key="hfqday" if "hfqday" in block else "day"
                raw=block.get(key)
                if not isinstance(raw,list):raise ValueError("missing K-line array")
                page={}
                for x in raw:
                    d=date.fromisoformat(x[0])
                    if d>cursor:raise ValueError("provider exceeded cursor")
                    o,c,h,l=map(float,x[1:5]);p=(o,h,l,c)
                    if not valid(p):raise ValueError("invalid provider OHLC")
                    if d in page and page[d]!=p:raise ValueError("conflicting duplicate date")
                    page[d]=p
                return page,key,host
            except Exception as e:err=e
        time.sleep(1+attempt)
    raise RuntimeError("native request failed: "+type(err).__name__+" "+str(err)[:180])

def fetch(row,start,end):
    all_rows={};cursor=end;pages=[]
    for iteration in range(100):
        if cursor<start:break
        page,key,host=request_page(row,start,cursor)
        if not page:break
        earliest,latest=min(page),max(page)
        pages.append({"start":str(start),"cursor":str(cursor),"earliest":str(earliest),"latest":str(latest),"count":len(page),"key":key,"host":host})
        for d,p in page.items():
            if start<=d<=end:
                if d in all_rows and all_rows[d][0]!=p:raise ValueError("inconsistent page overlap")
                all_rows[d]=(p,key,host)
        if earliest<=start:break
        new_cursor=earliest-timedelta(days=1)
        if new_cursor>=cursor:raise ValueError("pagination did not advance")
        cursor=new_cursor
        time.sleep(.2)
    else:raise RuntimeError("page limit exceeded")
    return all_rows,pages

def audit_and_stage(row,old,run_id,db):
    s=row["symbol"];stat={"symbol":s,"expected":len(old),"status":"error"}
    try:
        source,pages=fetch(row,min(old),max(old))
        overlap=sorted(set(old)&set(source));missing=sorted(set(old)-set(source));extra=sorted(set(source)-set(old))
        stat.update(matched=len(overlap),missing_dates=[str(d) for d in missing],extra_dates=[str(d) for d in extra],pages=pages)
        dates=sorted(old);previous_dates={d:dates[i-1] if i else None for i,d in enumerate(dates)}
        vals=[];counts=Counter();large=[];oldflat=newflat=0;prev=None;maxdiff=0.
        for d in overlap:
            r=old[d];o=tuple(float(r[k]) for k in FIELDS);p,key,host=source[d]
            selected,selection=choose(o,p)
            counts[selection]+=1;counts[key]+=1
            counts["old_2dp"]+=int(grid(o[3],100));counts["new_2dp"]+=int(grid(selected[3],100))
            counts["close_changed"]+=int(abs(selected[3]-o[3])>1e-10)
            counts["ohlc_changed"]+=int(any(abs(x-y)>1e-10 for x,y in zip(o,selected)))
            counts["outside_half_cent"]+=int(any(abs(x-y)>.005001 for x,y in zip(o,p)))
            if prev:
                po,pn=prev[1],prev[2]
                # Compare only consecutive baseline observations (do not bridge missing coverage).
                if prev[0]==previous_dates[d]:
                    diff=math.log(selected[3]/pn)-math.log(o[3]/po)
                    maxdiff=max(maxdiff,abs(diff))
                    counts["return_diff_gt_0_5pct"]+=int(abs(diff)>.005)
                    counts["return_diff_gt_2pct"]+=int(abs(diff)>.02)
                    oldflat+=int(o[3]==po);newflat+=int(selected[3]==pn)
                    if abs(diff)>.02:large.append({"date":str(d),"old_return":o[3]/po-1,"new_return":selected[3]/pn-1,"log_difference":diff,"provider_key":key})
            prev=(d,o[3],selected[3])
            vals.append((VERSION,s,d,*selected,r["volume"],r["amount"],r["instrument_type"],*p,key,selection,host+"/appstock/app/newfqkline/get"))
        stat.update(dict(counts));stat.update(old_flat=oldflat,new_flat=newflat,max_return_log_diff=maxdiff,large_return_differences=large)
        stat["status"]="complete" if not missing and not extra and len(overlap)==len(old) else "partial"
        # Complete or partial coverage can be staged, never declared validated.
        with psycopg2.connect(db,connect_timeout=30) as conn:
            with conn.cursor() as cur:
                cur.execute("select status from research.daily_hfq_versions where version_id=%s",(VERSION,))
                if cur.fetchone()[0] not in ('building','partial'):raise RuntimeError("version is not writable")
                cur.execute("delete from research.daily_hfq_rebuild where version_id=%s and symbol=%s",(VERSION,s))
                if vals:
                    execute_values(cur,"""insert into research.daily_hfq_rebuild(version_id,symbol,date,open,high,low,close,volume,amount,instrument_type,provider_open,provider_high,provider_low,provider_close,provider_key,price_selection,source_ref) values %s""",vals,page_size=1000)
                cur.execute("""insert into research.daily_hfq_rebuild_audit(version_id,symbol,run_id,status,report) values(%s,%s,%s,%s,%s)
                on conflict(version_id,symbol) do update set run_id=excluded.run_id,status=excluded.status,report=excluded.report,checked_at=now()""",(VERSION,s,run_id,stat["status"],Json(stat)))
        return stat
    except Exception as e:
        stat.update(status="error",error_type=type(e).__name__)
        if isinstance(e,(RuntimeError,ValueError)):stat["error"]=str(e)[:240]
        return stat

def run_one(row,old,run_id,db):
    return audit_and_stage(row,old,run_id,db)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--run-id",required=True);ap.add_argument("--workers",type=int,default=3);args=ap.parse_args()
    db=sync.database_url();by={}
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select * from research.daily_hfq_legacy_20261229 order by symbol,date")
            for r in cur.fetchall():by.setdefault(r["symbol"],{})[r["date"]]=r
    universe={r["symbol"]:r for r in sync.load_universe(Path(__file__).with_name("tencent_daily_universe.csv"))}
    if set(by)!=set(universe):raise RuntimeError("frozen symbol set differs from configured universe")
    # Use symbol-specific predecessor in audit; dates overlap across assets.
    report={"version":VERSION,"cutoff":str(CUTOFF),"run_id":args.run_id,"symbols":{}}
    # Keep predecessor local to each worker via explicit function argument below.
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures={pool.submit(run_one,universe[s],by[s],args.run_id,db):s for s in sorted(by)}
        for future in as_completed(futures):
            stat=future.result();report["symbols"][futures[future]]=stat
            print("HFQ_STAGE "+json.dumps({k:v for k,v in stat.items() if k not in ("pages","large_return_differences","missing_dates","extra_dates")},ensure_ascii=False),flush=True)
            Path("daily-hfq-rebuild.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute("select count(*),count(distinct symbol) from research.daily_hfq_rebuild where version_id=%s",(VERSION,))
            n,syms=cur.fetchone()
            # Preserve the frozen database representation exactly, without a
            # Python float/SQL text serialization round trip.
            cur.execute("""update research.daily_hfq_rebuild n set volume=o.volume,amount=o.amount,instrument_type=o.instrument_type
            from research.daily_hfq_legacy_20261229 o where n.version_id=%s and n.symbol=o.symbol and n.date=o.date
            and (n.volume is distinct from o.volume or n.amount is distinct from o.amount or n.instrument_type is distinct from o.instrument_type)""",(VERSION,))
            corrected_liquidity_rows=cur.rowcount
            cur.execute("""select count(*) from research.daily_hfq_rebuild n join research.daily_hfq_legacy_20261229 o using(symbol,date) where n.version_id=%s and (n.volume is distinct from o.volume or n.amount is distinct from o.amount or n.instrument_type is distinct from o.instrument_type)""",(VERSION,))
            liquidity_conflicts=cur.fetchone()[0]
            expected=sum(len(v) for v in by.values())
            ok=n==expected and syms==len(by) and liquidity_conflicts==0 and all(x["status"]=="complete" for x in report["symbols"].values())
            status="candidate" if ok else "partial"
            cur.execute("update research.daily_hfq_versions set status=%s,completed_at=now() where version_id=%s and status in ('building','partial')",(status,VERSION))
            cur.execute("""update research.dataset_registry set coverage_start=(select min(date) from research.daily_hfq_rebuild where version_id=%s),coverage_end=(select max(date) from research.daily_hfq_rebuild where version_id=%s),row_count=%s,symbol_count=%s,coverage_checked_at=now(),updated_at=now(),notes=%s where dataset_id='etf_daily_hfq_v2'""",(VERSION,VERSION,n,syms,"version_id="+VERSION+"; "+status+"; not production or independently validated"))
    report.update(status=status,expected=expected,rows=n,symbols_count=syms,liquidity_conflicts=liquidity_conflicts,corrected_liquidity_rows=corrected_liquidity_rows)
    Path("daily-hfq-rebuild.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("HFQ_FINAL "+json.dumps({k:v for k,v in report.items() if k!="symbols"}),flush=True)
    if not ok:raise SystemExit(2)
if __name__=="__main__":main()
