#!/usr/bin/env python3
"""D2.7 targeted independent source recovery. Read v2, create v3; keep v2 immutable."""
from pathlib import Path
import json,time
from collections import Counter
import psycopg2
from psycopg2.extras import RealDictCursor,execute_values
import tencent_daily_sync as sync
from repair_daily_liquidity_crosscheck import fetch_em
from audit_d23_independent_sources import good,near,valid_vwap
OLD="liq_20270101_v2";NEW="liq_20270101_v3"
def main():
    db=sync.database_url()
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select count(*) from research.daily_liquidity_v2 where version_id=%s",(NEW,))
            if cur.fetchone()["count"]:raise RuntimeError("v3 already exists; immutable")
            cur.execute("""select l.*,b.open,b.high,b.low,b.close from research.daily_liquidity_v2 l join research.daily_bfq_rebuild b using(symbol,date)
                where l.version_id=%s and b.version_id='tencent_bfq_v1_20261229' and l.status like 'unresolved%%' order by symbol,date""",(OLD,))
            targets=cur.fetchall()
    by={}
    for r in targets:by.setdefault(r["symbol"],[]).append(r)
    universe={r["symbol"]:r for r in sync.load_universe(Path(__file__).with_name("tencent_daily_universe.csv"))}
    out={};vals=[]
    for s,rows in sorted(by.items()):
        report={"symbol":s,"targets":len(rows),"eligible":0,"request_errors":[],"rejections":[]};out[s]=report;got={}
        for y in sorted({r["date"].year for r in rows}):
            dates=[r["date"] for r in rows if r["date"].year==y]
            try:got.update(fetch_em(universe[s],min(dates),max(dates)))
            except Exception as e:report["request_errors"].append({"year":y,"error":str(e)[:200]})
        for r in rows:
            d=r["date"];z=got.get(d);reason=None
            if not z:reason="no_independent_data"
            elif not all(near(x,r[k]) for x,k in zip(z[2:6],("open","high","low","close"))):reason="price_conflict"
            elif not (near(z[6],r["provider_volume"],.01,100) and near(z[7],r["provider_amount"],.01,50)):reason="source_disagreement"
            elif not (valid_vwap(z[6],z[7],r["low"],r["high"]) and valid_vwap(r["provider_volume"],r["provider_amount"],r["low"],r["high"])):reason="vwap_gate"
            if reason:report["rejections"].append({"date":str(d),"reason":reason});continue
            v,amt=z[6],z[7]
            if r["status"]=="unresolved_missing":
                if good(r["volume"]):
                    if not near(r["volume"],v,.01,100):reason="old_positive_volume_conflict"
                    v=r["volume"]
                if good(r["amount"]):
                    if not near(r["amount"],amt,.01,50):reason="old_positive_amount_conflict"
                    amt=r["amount"]
                if not valid_vwap(v,amt,r["low"],r["high"]):reason="retained_pair_invalid"
            if reason:report["rejections"].append({"date":str(d),"reason":reason});continue
            vals.append((NEW,s,d,v,amt,r["status"]))
            report["eligible"]+=1
        print("D27 "+json.dumps({k:v for k,v in report.items() if k!="rejections"}),flush=True)
    with psycopg2.connect(db,connect_timeout=30) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""insert into research.daily_liquidity_v2(version_id,symbol,date,volume,amount,old_volume,old_amount,sina_volume,sina_amount,provider_volume,provider_amount,status,source_ref)
            select %s,symbol,date,volume,amount,old_volume,old_amount,sina_volume,sina_amount,provider_volume,provider_amount,status,source_ref from research.daily_liquidity_v2 where version_id=%s""",(NEW,OLD))
            if vals:
                execute_values(cur,"""update research.daily_liquidity_v2 l set volume=i.volume,amount=i.amount,status='dual_source_repair',source_ref='D2.7 Eastmoney BFQ shares/CNY and Tencent BFQ + VWAP crosscheck'
                from (values %s) as i(version_id,symbol,date,volume,amount,old_status)
                where l.version_id=i.version_id and l.symbol=i.symbol and l.date=i.date and l.status=i.old_status""",vals,template="(%s::text,%s::text,%s::date,%s::double precision,%s::double precision,%s::text)",page_size=1000)
                if cur.rowcount!=len(vals):raise RuntimeError("repair count mismatch")
            cur.execute("select status,count(*) n from research.daily_liquidity_v2 where version_id=%s group by status order by status",(NEW,));totals=cur.fetchall()
            if sum(r["n"] for r in totals)!=33737:raise RuntimeError("coverage mismatch")
    print("D27_FINAL "+json.dumps({"new_repairs":len(vals),"totals":totals}),flush=True)
    Path("d27-residual.json").write_text(json.dumps({"version":NEW,"new_repairs":len(vals),"totals":totals,"symbols":out,"repairs":vals},default=str,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
