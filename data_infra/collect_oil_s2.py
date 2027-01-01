"""S2 collection only; no signals or backtests. All historical availability unknown."""
import os, io, json, hashlib, datetime as dt, pathlib, math
import requests, pandas as pd, psycopg2
from psycopg2.extras import execute_values, Json
OUT=pathlib.Path("oil-s2-output")
OUT.mkdir(exist_ok=True)
START="2015-01-01"
BUCKET="etf-investment-research"
SOURCES=[
 ("oil_iv","OVX_CLOSE","index_points",None,"https://cdn.cboe.com/api/global/us_indices/daily_prices/OVX_History.csv","cboe"),
 ("oil_iv","OVX_CLOSE_FRED","index_points",None,"https://fred.stlouisfed.org/series/OVXCLS#OVXCLS","fred"),
 ("oil_futures_curve","WTI_SPOT_FRED","USD/barrel","USD","https://fred.stlouisfed.org/series/DCOILWTICO#DCOILWTICO","fred"),
 ("oil_futures_curve","BRENT_SPOT_FRED","USD/barrel","USD","https://fred.stlouisfed.org/series/DCOILBRENTEU#DCOILBRENTEU","fred"),
 ("oil_futures_curve","WTI_C1","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RCLC1d.xls","eia"),
 ("oil_futures_curve","WTI_C2","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RCLC2d.xls","eia"),
 ("oil_futures_curve","WTI_C3","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RCLC3d.xls","eia"),
 ("oil_futures_curve","WTI_C4","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RCLC4d.xls","eia"),
 ("oil_futures_curve","WTI_SPOT","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RWTCd.xls","eia"),
 ("oil_futures_curve","BRENT_SPOT","USD/barrel","USD","https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls","eia"),
 ("oil_inventory","US_COMMERCIAL_CRUDE_EX_SPR","thousand_barrels",None,"https://www.eia.gov/dnav/pet/hist_xls/WCESTUS1w.xls","eia"),
 ("oil_inventory","CUSHING_CRUDE","thousand_barrels",None,"https://www.eia.gov/dnav/pet/hist_xls/W_EPC0_SAX_YCUOK_MBBLw.xls","eia"),
 ("oil_inventory","US_CRUDE_PRODUCTION","thousand_barrels/day",None,"https://www.eia.gov/dnav/pet/hist_xls/WCRFPUS2w.xls","eia"),
 ("oil_cot","WTI_NYMEX","contracts",None,"https://publicreporting.cftc.gov/resource/72hh-3qpy.json","cftc"),
]
def retrieve(url,kind):
    params=None
    if kind=="fred":
        params={"id":url.split("#")[-1],"cosd":START}
        url="https://fred.stlouisfed.org/graph/fredgraph.csv"
    if kind=="cftc":
        params={"$where":"cftc_contract_market_code='067651' AND report_date_as_yyyy_mm_dd >= '2015-01-01T00:00:00'","$limit":5000,"$order":"report_date_as_yyyy_mm_dd"}
    r=requests.get(url,params=params,headers={"User-Agent":"ETF-research-data-collector/1.0"},timeout=35)
    r.raise_for_status()
    return r.content,r.url
def parse(raw,kind,series):
    if kind=="cboe":
        d=pd.read_csv(io.BytesIO(raw)); d.columns=[str(c).strip().upper() for c in d]
        col = next((k for k in ("CLOSE","OVX","OVXCLS") if k in d.columns),None)
        if col is None: raise ValueError("Unexpected OVX columns: "+str(list(d.columns)))
        return [(series,x,y) for x,y in zip(d["DATE"],d[col])]
    if kind=="fred":
        d=pd.read_csv(io.BytesIO(raw))
        if d.shape[1]!=2: raise ValueError("Unexpected FRED shape")
        return [(series,x,y) for x,y in d.itertuples(index=False,name=None)]
    if kind=="eia":
        d=pd.read_excel(io.BytesIO(raw),sheet_name="Data 1",skiprows=2)
        if d.shape[1]!=2: raise ValueError("Unexpected EIA workbook shape")
        return [(series,x,y) for x,y in d.iloc[:,:2].itertuples(index=False,name=None)]
    d=json.loads(raw)
    if not isinstance(d,list) or len(d)>=5000: raise ValueError("CFTC response invalid or truncated")
    cols={"open_interest_all":"OI","m_money_positions_long_all":"MM_LONG","m_money_positions_short_all":"MM_SHORT","m_money_positions_spread":"MM_SPREAD","prod_merc_positions_long":"PROD_LONG","prod_merc_positions_short":"PROD_SHORT","swap_positions_long_all":"SWAP_LONG","swap__positions_short_all":"SWAP_SHORT"}
    rows=[]
    for item in d:
        if str(item.get("cftc_contract_market_code"))!="067651": raise ValueError("CFTC code mismatch")
        for field,suffix in cols.items():
            if field in item: rows.append((series+"_"+suffix,item["report_date_as_yyyy_mm_dd"],item[field]))
    if not rows or not any(x[0].endswith("MM_LONG") for x in rows) or not any(x[0].endswith("MM_SHORT") for x in rows): raise ValueError("CFTC required fields missing")
    return rows
def main():
    summary=[]; successes=0
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    s3=None
    if all(os.getenv("R2_"+k) for k in ("ENDPOINT_URL","ACCESS_KEY_ID","SECRET_ACCESS_KEY")):
        import boto3
        s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    for ds,series,unit,currency,url,kind in SOURCES:
        entry={"dataset_id":ds,"series":series,"source":url}
        try:
            raw,actual_url=retrieve(url,kind)
            digest=hashlib.sha256(raw).hexdigest()
            ext={"cboe":"csv","eia":"xls","cftc":"json","fred":"csv"}[kind]
            filename=series+"_"+digest[:16]+"."+ext
            (OUT/filename).write_bytes(raw)
            entry.update(sha256=digest,bytes=len(raw),file=filename)
            rows=[]; seen=set()
            for sid,d,v in parse(raw,kind,series):
                date=pd.to_datetime(d,errors="coerce")
                if pd.isna(date) or date.date().isoformat()<START or date.date()>dt.date.today(): continue
                try: value=float(v)
                except (ValueError,TypeError): continue
                if not math.isfinite(value): continue
                if ds=="oil_iv" and value<=0: raise ValueError("Nonpositive OVX")
                if ds in ("oil_inventory","oil_cot") and value<0: raise ValueError("Negative stock/position")
                day=date.date().isoformat()
                if (sid,day) in seen: raise ValueError("Duplicate series/date")
                seen.add((sid,day))
                # Content-addressed revision per observation, raw snapshot hash retained separately.
                rev=hashlib.sha256(f"{kind}|{sid}|{day}|{value:.17g}".encode()).hexdigest()
                rows.append((ds,sid,day,rev,value,unit,currency,"unknown",actual_url,digest,Json({"snapshot_sha256":digest,"historical_vintage":"unknown","source_kind":kind})))
            if len(rows)<100: raise ValueError("Insufficient parsed data")
            dates=[r[2] for r in rows]; entry.update(rows=len(rows),start=min(dates),end=max(dates),series_ids=sorted({r[1] for r in rows}))
            archive="artifact_only"
            key=f"raw/{ds}/{series}/{digest}.{ext}"
            if s3:
                try:
                    s3.put_object(Bucket=BUCKET,Key=key,Body=raw)
                    obj=s3.get_object(Bucket=BUCKET,Key=key)["Body"].read()
                    if hashlib.sha256(obj).hexdigest()!=digest or len(obj)!=len(raw): raise ValueError("R2 readback mismatch")
                    archive="r2_verified_bytes"
                except Exception as exc: entry["archive_error"]=type(exc).__name__
            with conn:
                with conn.cursor() as cur:
                    execute_values(cur,"""insert into research.external_observations
                    (dataset_id,series_id,observation_date,revision_id,value,unit,currency,availability_basis,source_uri,source_ref,payload)
                    values %s on conflict do nothing""",rows,page_size=500)
                    if archive=="r2_verified_bytes":
                        cur.execute("""insert into research.dataset_partitions
                        (dataset_id,version,object_key,backend,bucket,format,start_date,end_date,bytes,sha256,status,source_ref,verified_at)
                        values (%s,%s,%s,'r2',%s,%s,%s,%s,%s,%s,'verified',%s,now()) on conflict do nothing""",
                        (ds,digest,key,BUCKET,ext,min(dates),max(dates),len(raw),digest,actual_url))
                    cur.execute("""update research.dataset_registry r set status='active',pit_status='unverified',
                    source_name='Cboe / EIA / CFTC (see source_uri)',time_zone='America/New_York',
                    coverage_start=q.first,coverage_end=q.last,row_count=q.n,symbol_count=q.s,
                    coverage_checked_at=now(),updated_at=now()
                    from (select min(observation_date) first,max(observation_date) last,count(*) n,count(distinct series_id) s
                    from research.external_observations where dataset_id=%s) q where r.dataset_id=%s
                    and r.pit_status in ('unknown','unverified')""",(ds,ds))
                    cur.execute("select count(*) from research.external_observations where dataset_id=%s and series_id=any(%s) and source_ref=%s",(ds,entry["series_ids"],digest))
                    entry["readback_snapshot_rows"]=cur.fetchone()[0]
            entry.update(status="collected_unverified_pit",archive=archive)
            successes+=1
        except Exception as exc:
            conn.rollback()
            entry.update(status="failed",error=type(exc).__name__,detail=str(exc)[:240] if isinstance(exc,(ValueError,KeyError,requests.HTTPError)) else "")
        summary.append(entry)
        print(json.dumps(entry,ensure_ascii=False),flush=True)
    conn.close()
    (OUT/"manifest.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False))
    if not successes: raise SystemExit("No series collected")
if __name__=="__main__": main()
