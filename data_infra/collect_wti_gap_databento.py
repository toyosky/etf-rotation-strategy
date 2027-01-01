"""S2 WTI gap only. No public redistribution, no production use."""
import os, json, hashlib, pathlib, tempfile, math, re, shutil
import boto3
from botocore.exceptions import ClientError
from decimal import Decimal
import databento as db
import pandas as pd
import psycopg2
from psycopg2.extras import Json, execute_values

START="2024-03-18"
END="2027-01-01T07:00:00Z"
CAP=Decimal("5.43")
BASE=dict(dataset="GLBX.MDP3", symbols=["CL.FUT"], stype_in="parent", start=START,end=END)
SCHEMAS=("definition","statistics")
DS="oil_futures_curve"
SOURCE="https://databento.com/docs/schemas-and-data-formats/statistics"
PREFIX="wti_gap_20240318_20270101_v1"
BUCKET="etf-investment-research"
R2PREFIX="raw/oil_futures_curve/databento/"+PREFIX
def file_sha(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def log(x): print(json.dumps(x,default=str),flush=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    client=db.Historical(os.environ["DATABENTO_API_KEY"])
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    probe=R2PREFIX+"/write-probe"
    s3.put_object(Bucket=BUCKET,Key=probe,Body=b"r2-read-write-v1")
    assert s3.get_object(Bucket=BUCKET,Key=probe)["Body"].read()==b"r2-read-write-v1"
    s3.delete_object(Bucket=BUCKET,Key=probe)
    with conn.cursor() as cur:
        cur.execute("select pg_try_advisory_lock(hashtext(%s))",(PREFIX,))
        if not cur.fetchone()[0]: raise RuntimeError("concurrent acquisition")
        cur.execute("select has_table_privilege(current_user,'research.dataset_partitions','INSERT,SELECT,UPDATE')")
        if not cur.fetchone()[0]: raise RuntimeError("partition index unavailable")
        cur.execute("select object_key,status,sha256 from research.dataset_partitions where dataset_id=%s and version=%s",(DS,PREFIX))
        previous={r[0]:(r[1],r[2]) for r in cur.fetchall()}
    conn.commit()
    if any(x[0]=="staged" for x in previous.values()): raise RuntimeError("prior request outcome uncertain; no automatic paid retry")
    quotes={}
    sizes={}
    for schema in SCHEMAS:
        key=R2PREFIX+"/"+schema+".dbn.zst"
        quotes[schema]=Decimal(str(client.metadata.get_cost(schema=schema,**BASE)))
        sizes[schema]=int(client.metadata.get_billable_size(schema=schema,**BASE))
    total=sum(quotes.values())
    log({"quotes_usd":quotes,"total_estimated_usd":total,"cap_usd":CAP,"billable_bytes":sizes,"range":BASE})
    if total>CAP or sum(sizes.values())>5_000_000_000 or shutil.disk_usage(tempfile.gettempdir()).free < 2*sum(sizes.values())+500_000_000: raise RuntimeError("price or data size exceeds approved acquisition scope")
    with tempfile.TemporaryDirectory() as tmp:
        files={}; hashes={}
        for schema in SCHEMAS:
            key=R2PREFIX+"/"+schema+".dbn.zst"
            path=pathlib.Path(tmp)/(schema+".dbn.zst")
            old=previous.get(key)
            if old:
                s3.download_file(BUCKET,key,str(path))
                digest=file_sha(path)
                if digest!=old[1]: raise RuntimeError("stored raw integrity failure")
                log({"schema":schema,"reused":True,"bytes":path.stat().st_size,"sha256":digest})
            else:
                # Persistent purchase intent before provider call; never retry an uncertain request.
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("""insert into research.dataset_partitions
                          (dataset_id,version,object_key,backend,bucket,format,start_date,end_date,status,source_ref)
                          values (%s,%s,%s,'r2',%s,'dbn.zst',%s,%s,'staged',%s)""",
                          (DS,PREFIX,key,BUCKET,START,"2026-12-31",SOURCE))
                client.timeseries.get_range(schema=schema,path=path,**BASE)
                if not path.exists() or path.stat().st_size==0: raise RuntimeError("empty paid download")
                digest=file_sha(path)
                size=path.stat().st_size
                s3.upload_file(str(path),BUCKET,key,ExtraArgs={"Metadata":{"sha256":digest}})
                check=pathlib.Path(tmp)/(schema+".verify")
                s3.download_file(BUCKET,key,str(check))
                if file_sha(check)!=digest or check.stat().st_size!=size: raise RuntimeError("raw readback hash mismatch")
                check.unlink()
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("""update research.dataset_partitions set bytes=%s,sha256=%s,status='verified',verified_at=now()
                          where dataset_id=%s and version=%s and object_key=%s""",(size,digest,DS,PREFIX,key))
                log({"schema":schema,"stored":True,"r2_key":key,"bytes":size,"sha256":digest})
            files[schema]=path;hashes[schema]=digest
        log({"status":"raw_archive_complete","schemas":list(files),"hashes":hashes,"candidate_curve_not_built":True})
    conn.close()
if __name__=="__main__":
    try: main()
    except Exception as exc:
        # Do not print provider error strings, credentials, licensed values.
        log({"status":"failed","error_type":type(exc).__name__,"safe_detail":str(exc) if isinstance(exc,RuntimeError) and str(exc) in ("concurrent acquisition","private staging unavailable or DB size guard","prior request outcome uncertain; no automatic paid retry","price or data size exceeds approved acquisition scope","stored raw integrity failure","empty paid download","raw readback hash mismatch","ambiguous contract definitions; raw retained","no valid settlement records; raw retained","incomplete first-three settlement curve; raw retained") else "inspect private staging and schema metadata"})
        raise SystemExit(1)
