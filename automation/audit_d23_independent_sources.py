#!/usr/bin/env python3
"""D2.3 independent raw-price/turnover and corporate-action audit, read-only SQL.
No market-data changes. Missing source or action page is not evidence of no event."""
import json,re,sys,math,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
import tencent_daily_sync as sync
def good(v):return v is not None and math.isfinite(float(v)) and float(v)>0
def near(a,b,r=.001,t=.001):return good(a) and good(b) and abs(a-b)<=max(t,r*max(abs(a),abs(b)))
def valid_vwap(v,a,l,h):return good(v) and good(a) and l-.002<=a/v<=h+.002
def worker(s,ts):
    import akshare as ak
    import requests
    result={"symbol":s,"sina":{},"actions":{}}
    try:
        f=ak.fund_etf_hist_sina(symbol=ts).rename(columns={"日期":"date","开盘":"open","最高":"high","最低":"low","收盘":"close","成交量":"volume","成交额":"amount"})
        f["date"]=pd.to_datetime(f["date"]).dt.strftime("%Y-%m-%d")
        f=f.drop_duplicates("date").set_index("date")
        result["sina"]={"rows":json.loads(f[["open","high","low","close","volume","amount"]].to_json(orient="index"))}
    except Exception as e:result["sina"]={"error":type(e).__name__+": "+str(e)[:180]}
    try:
        url="https://fundf10.eastmoney.com/fhsp_"+s+".html"
        r=requests.get(url,headers={"User-Agent":"Mozilla/5.0"},timeout=12);r.raise_for_status()
        from bs4 import BeautifulSoup
        soup=BeautifulSoup(r.content,"html.parser")
        tables=[]
        for table in soup.find_all("table"):
            rows=[[c.get_text(" ",strip=True) for c in tr.find_all(["th","td"])] for tr in table.find_all("tr")]
            if any(any("除息日" in c or "拆分折算日" in c for c in row) for row in rows):tables.append(rows)
        result["actions"]={"url":url,"tables":tables,"status":"returned_tables" if tables else "unverified_no_tables"}
    except Exception as e:result["actions"]={"error":type(e).__name__+": "+str(e)[:180]}
    print("WORKER "+json.dumps(result,ensure_ascii=False))
def main():
    db=sync.database_url()
    with psycopg2.connect(db,connect_timeout=30) as c:
        c.set_session(readonly=True)
        with c.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""select b.*,h.close hfq_close,h.open hfq_open,h.high hfq_high,h.low hfq_low,h.provider_key from research.daily_bfq_rebuild b join research.daily_hfq_rebuild h using(symbol,date) where b.version_id='tencent_bfq_v1_20261229' and h.version_id='tencent_hfq_v2_20261229' order by symbol,date""")
            rows=cur.fetchall()
    by={}
    for r in rows:by.setdefault(r["symbol"],[]).append(r)
    universe={r["symbol"]:r["tencent_symbol"] for r in sync.load_universe(Path(__file__).with_name("tencent_daily_universe.csv"))}
    def one(s):
        try:
            p=subprocess.run([sys.executable,__file__,"--worker",s,universe[s]],capture_output=True,text=True,timeout=45)
            result=json.loads(next(x[7:] for x in p.stdout.splitlines() if x.startswith("WORKER ")))
        except Exception as e:result={"sina":{"error":type(e).__name__},"actions":{"error":type(e).__name__}}
        sina=result["sina"].pop("rows",{}); stat={"symbol":s,"expected":len(by[s]),"sina_coverage":0,"close_match":0,"ohlc_match":0,"liquidity_overlap":0,"liquidity_agreement":0,"missing_legacy_dual_valid":0,"legacy_outside_sina_tencent_agree":0,"sina_errors":result["sina"],"actions":result["actions"]}
        price_conf=[];liq_candidates=[]
        for r in by[s]:
            d=str(r["date"]);a=sina.get(d)
            if not a:continue
            stat["sina_coverage"]+=1
            close_ok=near(a["close"],r["close"]);price_ok=all(near(a[k],r[k]) for k in ("open","high","low","close"))
            stat["close_match"]+=int(close_ok);stat["ohlc_match"]+=int(price_ok)
            if not price_ok:price_conf.append({"date":d,"sina":[a[k] for k in ("open","high","low","close")],"tencent":[r[k] for k in ("open","high","low","close")]})
            v,amt=a["volume"],a["amount"];pv,pa=r["provider_volume"],r["provider_amount"]
            if good(v) and good(amt) and good(pv) and good(pa):
                stat["liquidity_overlap"]+=1
                agree=near(v,pv,.01,1) and near(amt,pa,.01,50)
                stat["liquidity_agreement"]+=int(agree)
                if price_ok and agree and valid_vwap(v,amt,r["low"],r["high"]) and valid_vwap(pv,pa,r["low"],r["high"]):
                    missing=not good(r["volume"]) or not good(r["amount"])
                    outside=not missing and not valid_vwap(r["volume"],r["amount"],r["low"],r["high"])
                    # distinguish a candidate from permission to overwrite existing good fields
                    if missing:stat["missing_legacy_dual_valid"]+=1
                    if outside:stat["legacy_outside_sina_tencent_agree"]+=1
                    if missing or outside:liq_candidates.append({"date":d,"missing":missing,"old_volume":r["volume"],"old_amount":r["amount"],"sina_volume":v,"sina_amount":amt,"tencent_volume":pv,"tencent_amount":pa})
        stat["price_conflicts"]=price_conf;stat["liquidity_candidates"]=liq_candidates
        return stat
    out={}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for stat in ex.map(one,sorted(by)):
            s=stat["symbol"];out[s]=stat
            print("D23 "+json.dumps({k:v for k,v in stat.items() if k not in ("price_conflicts","liquidity_candidates")},ensure_ascii=False),flush=True)
    Path("d23-independent-audit.json").write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str))
    print("D23_FINAL "+json.dumps({k:sum(v[k] for v in out.values()) for k in ("expected","sina_coverage","close_match","ohlc_match","liquidity_overlap","liquidity_agreement","missing_legacy_dual_valid","legacy_outside_sina_tencent_agree")}),flush=True)
if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":worker(sys.argv[2],sys.argv[3])
    else:main()
