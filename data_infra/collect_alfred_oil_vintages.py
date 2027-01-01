import os, re, io, csv, json, hashlib, datetime as dt, time
import requests, pandas as pd, boto3, psycopg2
from psycopg2.extras import execute_values, Json
from bs4 import BeautifulSoup
from zoneinfo import ZoneInfo
BASE="https://alfred.stlouisfed.org"
BUCKET="etf-investment-research"
def log(x): print(json.dumps(x,default=str),flush=True)
def main():
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1))
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    session=requests.Session()
    session.headers.update({"User-Agent":"Oil research historical vintage audit/1.0"})
    for fred,sid in [("DCOILWTICO","WTI_SPOT"),("DCOILBRENTEU","BRENT_SPOT")]:
        form=session.get(BASE+"/series/downloaddata",params={"seid":fred},timeout=60);form.raise_for_status()
        soup=BeautifulSoup(form.text,"html.parser")
        options=sorted(set(x.get("value","") for x in soup.select("option") if re.fullmatch(r"20\d{2}-\d{2}-\d{2}",x.get("value",""))))
        # Require actual vintage option values, not arbitrary dates from page text.
        log({"series":sid,"vintage_options":len(options),"first":options[:2],"last":options[-2:]})
        dates=[x for x in options if "2015-01-01"<=x<="2026-12-31"]
        if len(dates)<500: raise ValueError("vintage list incomplete; inspect form")
        with conn.cursor() as cur:
            cur.execute("select observation_date,value from research.external_observations where dataset_id='oil_futures_curve' and series_id=%s",(sid,))
            targets=dict(cur.fetchall())
        states={}; revisions=[]; absent=0
        for start in range(0,len(dates),20):
            batch=dates[start:start+20]
            params={"id":fred,"vintage_date":",".join(batch),"cosd":max("2015-01-01",(dt.date.fromisoformat(batch[0])-dt.timedelta(days=60)).isoformat()),"coed":batch[-1]}
            # Full history is needed to detect older revisions; avoid limiting observation window.
            params["cosd"]="2015-01-01"
            r=session.get(BASE+"/graph/alfredgraph.csv",params=params,timeout=120);r.raise_for_status()
            b=r.content
            df=pd.read_csv(io.BytesIO(b))
            expected=[fred+"_"+v.replace("-","") for v in batch]
            if not set(expected).issubset(df.columns): raise ValueError("multi-vintage response columns do not match requested dates")
            h=hashlib.sha256(b).hexdigest()
            key="raw/oil_futures_curve/alfred/"+fred+"/"+h+".csv"
            s3.put_object(Bucket=BUCKET,Key=key,Body=b,Metadata={"sha256":h})
            assert hashlib.sha256(s3.get_object(Bucket=BUCKET,Key=key)["Body"].read()).hexdigest()==h
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""insert into research.dataset_partitions(dataset_id,version,object_key,backend,bucket,format,bytes,sha256,status,source_ref,verified_at) values ('oil_futures_curve',%s,%s,'r2',%s,'csv',%s,%s,'verified',%s,now()) on conflict do nothing""",(h,key,BUCKET,len(b),h,r.url))
            obs=pd.to_datetime(df.iloc[:,0]).dt.date
            for v,col in zip(batch,expected):
                vintage=dt.date.fromisoformat(v)
                vals={d:float(n) for d,n in zip(obs,pd.to_numeric(df[col],errors="coerce")) if d in targets and pd.notna(n) and d<=vintage}
                # Detect deletions too; keep as audit failure rather than silently forward fill.
                removed=set(states)-set(vals)
                if removed: absent+=len(removed)
                for d,n in vals.items():
                    if d not in states or states[d]!=n:
                        revisions.append((d,vintage,n,h,r.url))
                states=vals
            log({"series":sid,"batch_end":batch[-1],"processed_vintages":start+len(batch),"revisions":len(revisions)})
            time.sleep(1)
        if absent: raise ValueError("vintage deletions require explicit tombstone handling")
        first={}; last={}
        for d,v,n,h,url in revisions:
            first.setdefault(d,(v,n));last[d]=(v,n)
        log({"series":sid,"target_count":len(targets),"covered":len(first),"missing":len(set(targets)-set(first)),"revisions":len(revisions)-len(first),"first_differs":sum(abs(n-targets[d])>1e-8 for d,(v,n) in first.items()),"latest_differs":sum(abs(n-targets[d])>1e-8 for d,(v,n) in last.items())})
        rows=[]
        for d,v,n,h,url in revisions:
            # ALFRED provides a date, not a timestamp: use following US midnight.
            available=dt.datetime.combine(v+dt.timedelta(days=1),dt.time(),ZoneInfo("America/Chicago"))
            rev=hashlib.sha256(f"{sid}|{d}|{v}|{n}|ALFRED".encode()).hexdigest()
            rows.append(("oil_futures_curve",sid+"_ALFRED",d,rev,n,"USD/barrel","USD",available,"official_release",url,h,Json({"vintage_date":str(v),"pit_rule":"alfred_vintage_date_next_us_midnight","pit_grade":"A_date_vintage","source_series":fred,"not_exact_release_time":True})))
        with conn:
            with conn.cursor() as cur:
                execute_values(cur,"""insert into research.external_observations(dataset_id,series_id,observation_date,revision_id,value,unit,currency,available_at,availability_basis,source_uri,source_ref,payload) values %s on conflict do nothing""",rows,page_size=500)
                cur.execute("select count(*),count(distinct observation_date) from research.external_observations where dataset_id='oil_futures_curve' and series_id=%s",(sid+"_ALFRED",))
                log({"series":sid,"database_readback":cur.fetchone()})
    conn.close()
if __name__=="__main__": main()
