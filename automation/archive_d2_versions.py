#!/usr/bin/env python3
"""Freeze self-contained Parquet archives and verify actual R2 bytes if credentials exist.
No credentials logged. R2 unavailable => local workflow artifact, not an R2 success."""
import os,json,hashlib
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine
import psycopg2
from tencent_daily_sync import database_url
from full_market_ols_storage import _db_url
from datetime import date
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from data_infra.loader import DataLoader

def main():
    root=Path("d2-archive");root.mkdir(exist_ok=True)
    eng=create_engine(_db_url(database_url()),pool_pre_ping=True)
    datasets=[
      ("etf_daily_hfq_legacy_20261229","legacy_20261229","research.daily_hfq_legacy_20261229",None,"date"),
      ("etf_daily_hfq_v2","tencent_hfq_v2_20261229","research.daily_hfq_rebuild","tencent_hfq_v2_20261229","date"),
      ("etf_daily_bfq","tencent_bfq_v1_20261229","research.daily_bfq_rebuild","tencent_bfq_v1_20261229","date"),
      ("etf_corporate_actions","actions_20270101_v1","research.corporate_actions","actions_20270101_v1","effective_date"),
      ("etf_daily_tr","tr_20270101_v1","research.daily_tr_rebuild","tr_20270101_v1","date"),
      ("etf_daily_liquidity_v2","liq_20270101_v2","research.daily_liquidity_v2","liq_20270101_v2","date"),
      ("etf_daily_liquidity_v2","liq_20270101_v3","research.daily_liquidity_v2","liq_20270101_v3","date"),
      ("etf_daily_trading_status","status_20270101_v1","research.daily_trading_status","status_20270101_v1","date")]
    manifest=[];r2_ready=all(os.getenv(k) for k in ("R2_ENDPOINT_URL","R2_ACCESS_KEY_ID","R2_SECRET_ACCESS_KEY"));client=None
    if r2_ready:
        import boto3
        client=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    for ds,version,table,filter_version,dt in datasets:
        q="select * from "+table+(" where version_id=%(v)s" if filter_version else "")+" order by symbol,"+dt
        df=pd.read_sql_query(q,eng,params={"v":filter_version} if filter_version else None)
        if df.empty:raise RuntimeError("empty version "+version)
        if ds.startswith("etf_daily") and ds!="etf_daily_trading_status" and len(df)!=33737:raise RuntimeError("row count mismatch "+version)
        if ds=="etf_daily_trading_status" and len(df)!=33754:raise RuntimeError("state count mismatch")
        if ds=="etf_corporate_actions" and len(df)!=62:raise RuntimeError("event count mismatch")
        f=root/(version+".parquet");df.to_parquet(f,index=False,compression="zstd")
        if len(pd.read_parquet(f))!=len(df):raise RuntimeError("parquet roundtrip failed")
        raw=f.read_bytes();sha=hashlib.sha256(raw).hexdigest()
        key=f"snapshots/{ds}/version={version}/full.parquet"
        rec=dict(dataset=ds,version=version,rows=len(df),bytes=len(raw),sha256=sha,object_key=key,r2_verified=False)
        if client:
            try:
                bucket="etf-investment-research"
                # Never overwrite a conflicting immutable object.
                try:
                    with client.get_object(Bucket=bucket,Key=key)["Body"] as body: existing=body.read()
                except client.exceptions.NoSuchKey:existing=None
                if existing is None:client.put_object(Bucket=bucket,Key=key,Body=raw,ContentType="application/octet-stream")
                elif existing!=raw:raise RuntimeError("immutable object conflict")
                with client.get_object(Bucket=bucket,Key=key)["Body"] as body:actual=body.read()
                if actual!=raw:raise RuntimeError("R2 readback mismatch")
                with psycopg2.connect(database_url(),connect_timeout=30) as conn:
                    with conn.cursor() as cur:
                        cur.execute("""insert into research.dataset_partitions(dataset_id,version,object_key,backend,bucket,format,start_date,end_date,row_count,bytes,sha256,status,source_ref,verified_at)
                        values(%s,%s,%s,'r2',%s,'parquet',%s,%s,%s,%s,%s,'verified','D2 archive exact readback',now()) on conflict do nothing""",
                        (ds,version,key,bucket,min(df[dt]),max(df[dt]),len(df),len(raw),sha))
                rec["r2_verified"]=True
            except Exception as e:rec["r2_error_type"]=type(e).__name__
        manifest.append(rec);print("ARCHIVE "+json.dumps(rec),flush=True)
    # Save supporting coverage metadata (not inferred as certified).
    for table,file in [("research.corporate_action_coverage","corporate_action_coverage"),("research.daily_hfq_versions","hfq_versions"),("research.daily_bfq_versions","bfq_versions"),("research.daily_hfq_rebuild_audit","hfq_audit"),("research.daily_bfq_rebuild_audit","bfq_audit")]:
        df=pd.read_sql_query("select * from "+table,eng);p=root/(file+".json");p.write_text(df.to_json(orient="records",date_format="iso",force_ascii=False))
    (root/"manifest.json").write_text(json.dumps({"r2_credentials_present":r2_ready,"partitions":manifest},indent=2))
    # Actual connected reader integration, strict gate tested.
    dl=DataLoader()
    assert len(dl.read_daily_version("etf_daily_bfq","tencent_bfq_v1_20261229","2013-05-15","2026-12-29",exploratory=True))==33737
    assert len(dl.read_daily_version("etf_daily_hfq_v2","tencent_hfq_v2_20261229","2013-05-15","2026-12-29",exploratory=True))==33737
    rows=dl.read_tr_candidate("tr_20270101_v1","liq_20270101_v2","2013-05-15","2026-12-29",["501018","161226"],exploratory=True)
    assert len(rows)==5311
    try:dl.read_tr_candidate("tr_20270101_v1","liq_20270101_v2","2013-05-15","2026-12-29",["159934"],exploratory=True)
    except ValueError:pass
    else:raise RuntimeError("unresolved gold gate failed")
    print("ARCHIVE_FINAL "+json.dumps({"partitions":len(manifest),"r2_verified":sum(x["r2_verified"] for x in manifest),"r2_credentials_present":r2_ready,"loader_integration":"pass"}),flush=True)
if __name__=="__main__":main()
