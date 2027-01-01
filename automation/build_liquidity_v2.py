#!/usr/bin/env python3
"""D2.3A: repair only a separate liquidity version, using independently fetched Sina.
Preserve original source fields. Never update public, BFQ, or HFQ tables.
"""
import json,sys,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values
import tencent_daily_sync as sync
from audit_d23_independent_sources import good,near,valid_vwap
VERSION="liq_20270101_v2"

def main():
    db=sync.database_url()
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""select l.*,b.open,b.high,b.low,b.close from research.daily_liquidity_v2 l join research.daily_bfq_rebuild b using(symbol,date)
            where l.version_id=%s and b.version_id='tencent_bfq_v1_20261229' and l.status in ('unresolved_missing','unresolved_vwap','unresolved_disagreement') order by symbol,date""",(VERSION,))
            rows=cur.fetchall()
    by={}
    for r in rows:by.setdefault(r['symbol'],[]).append(r)
    universe={r['symbol']:r['tencent_symbol'] for r in sync.load_universe(Path(__file__).with_name('tencent_daily_universe.csv'))}
    def audit(s):
        stats={"symbol":s,"targets":len(by[s]),"applied":0,"repairs":[],"unresolved":[]}
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).with_name('audit_d23_independent_sources.py')),'--worker',s,universe[s]],capture_output=True,text=True,timeout=50)
            result=json.loads(next(x[7:] for x in p.stdout.splitlines() if x.startswith("WORKER ")))
            sina=result["sina"].get("rows",{})
        except Exception as exc:
            stats['error_type']=type(exc).__name__;return stats
        vals=[]
        for r in by[s]:
            d=str(r['date']);a=sina.get(d);reason=None
            if not a:reason="sina_missing"
            elif not all(near(a[k],r[k]) for k in ("open","high","low","close")):reason="price_conflict"
            elif not (near(a['volume'],r['provider_volume'],.01,1) and near(a['amount'],r['provider_amount'],.01,50)):reason="source_disagreement"
            elif not (valid_vwap(a['volume'],a['amount'],r['low'],r['high']) and valid_vwap(r['provider_volume'],r['provider_amount'],r['low'],r['high'])):reason="vwap_gate"
            if reason:
                stats['unresolved'].append({"date":d,"reason":reason,"old_status":r['status']});continue
            v,amt=a['volume'],a['amount']
            # On missing-only rows preserve the already positive field if the pair remains valid and agrees with both sources.
            if r['status']=='unresolved_missing':
                if good(r['old_volume']):
                    if not near(r['old_volume'],v,.01,1):reason="old_positive_volume_conflict"
                    v=r['old_volume']
                if good(r['old_amount']):
                    if not near(r['old_amount'],amt,.01,50):reason="old_positive_amount_conflict"
                    amt=r['old_amount']
                if not valid_vwap(v,amt,r['low'],r['high']):reason="retained_field_vwap_conflict"
            if reason:
                stats['unresolved'].append({"date":d,"reason":reason,"old_status":r['status']});continue
            vals.append((VERSION,s,r['date'],v,amt,a['volume'],a['amount'],r['status']))
            stats['repairs'].append({"date":d,"old_status":r['status'],"old_volume":r['old_volume'],"old_amount":r['old_amount'],"new_volume":v,"new_amount":amt,"sina_volume":a['volume'],"sina_amount":a['amount'],"provider_volume":r['provider_volume'],"provider_amount":r['provider_amount']})
        if vals:
            with psycopg2.connect(db,connect_timeout=30) as conn:
                with conn.cursor() as cur:
                    sql="""update research.daily_liquidity_v2 l set volume=i.volume,amount=i.amount,sina_volume=i.sina_volume,sina_amount=i.sina_amount,status='dual_source_repair',source_ref='AkShare Sina shares/CNY; Tencent BFQ and VWAP crosscheck'
                    from (values %s) as i(version_id,symbol,date,volume,amount,sina_volume,sina_amount,old_status)
                    where l.version_id=i.version_id and l.symbol=i.symbol and l.date=i.date and l.status=i.old_status"""
                    execute_values(cur,sql,vals,template="(%s::text,%s::text,%s::date,%s::double precision,%s::double precision,%s::double precision,%s::double precision,%s::text)",page_size=1000)
                    stats['applied']=cur.rowcount
        return stats
    out={}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for stat in ex.map(audit,sorted(by)):
            out[stat["symbol"]]=stat
            print("LIQ_STAGE "+json.dumps({k:v for k,v in stat.items() if k not in ("repairs","unresolved")},ensure_ascii=False),flush=True)
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select status,count(*) n from research.daily_liquidity_v2 where version_id=%s group by status order by status",(VERSION,));totals=cur.fetchall()
    Path("d23a-liquidity.json").write_text(json.dumps({"version":VERSION,"totals":totals,"symbols":out},ensure_ascii=False,indent=2,default=str))
    print("LIQ_FINAL "+json.dumps(totals),flush=True)
    if any("error_type" in v for v in out.values()):raise SystemExit(2)
if __name__=="__main__":main()
