import os, json, hashlib, datetime as dt, time
import requests, boto3, psycopg2
from psycopg2.extras import execute_values, Json
from zoneinfo import ZoneInfo
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
URL="https://api.stlouisfed.org/fred/series/observations"
BUCKET="etf-investment-research"
def log(x): print(json.dumps(x,default=str),flush=True)
def main():
    key=os.environ["FRED_API_KEY"]
    assert key
    session=requests.Session()
    session.mount("https://",HTTPAdapter(max_retries=Retry(total=3,backoff_factor=2,status_forcelist=[429,500,502,503,504],respect_retry_after_header=True)))
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1))
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    for fred,sid in [("DCOILWTICO","WTI_SPOT"),("DCOILBRENTEU","BRENT_SPOT")]:
        with conn.cursor() as cur:
            cur.execute("select observation_date,value from research.external_observations where dataset_id='oil_futures_curve' and series_id=%s",(sid,))
            targets=dict(cur.fetchall())
        records=[]; offset=0; total=None
        while total is None or offset<total:
            params={"series_id":fred,"api_key":key,"file_type":"json","realtime_start":"2015-01-01","realtime_end":"2026-12-31","observation_start":"2015-01-01","observation_end":"2026-12-31","output_type":1,"limit":10000,"offset":offset,"sort_order":"asc"}
            try:
                r=session.get(URL,params=params,timeout=(15,90))
                if r.status_code!=200:
                    log({"series":fred,"http_status":r.status_code})
                    raise RuntimeError("FRED HTTP failure")
                j=r.json()
            except requests.RequestException:
                raise RuntimeError("FRED network failure") from None
            obs=j["observations"]; n=int(j["count"])
            if total is not None and total!=n: raise ValueError("unstable pagination")
            total=n
            if not obs and offset<total: raise ValueError("empty page")
            # Archive response only; never record request URL containing API key.
            b=r.content; h=hashlib.sha256(b).hexdigest()
            obj=f"raw/oil_futures_curve/fred/{fred}/{h}.json"
            s3.put_object(Bucket=BUCKET,Key=obj,Body=b,Metadata={"sha256":h})
            assert hashlib.sha256(s3.get_object(Bucket=BUCKET,Key=obj)["Body"].read()).hexdigest()==h
            with conn:
                with conn.cursor() as cur:
                    cur.execute("""insert into research.dataset_partitions(dataset_id,version,object_key,backend,bucket,format,bytes,sha256,status,source_ref,verified_at) values ('oil_futures_curve',%s,%s,'r2',%s,'json',%s,%s,'verified',%s,now()) on conflict do nothing""",(h,obj,BUCKET,len(b),h,URL+"?series_id="+fred+"&output_type=1"))
            records.extend((x,h) for x in obs)
            offset+=len(obs)
            log({"series":fred,"received":offset,"total":total})
            if not obs: break
            time.sleep(1)
        by={}
        for x,h in records:
            d=dt.date.fromisoformat(x["date"])
            if d not in targets: continue
            v=dt.date.fromisoformat(x["realtime_start"]); e=dt.date.fromisoformat(x["realtime_end"])
            if v<d or e<v: raise ValueError("invalid vintage interval")
            val=None if x["value"]=="." else float(x["value"])
            by.setdefault(d,[]).append((v,e,val,h))
        rows=[]; first_diff=0; last_diff=0; revisions=0; covered=0; missing_versions=0
        for d,versions in sorted(by.items()):
            versions.sort(key=lambda x:x[0])
            for a,b in zip(versions,versions[1:]):
                if a[1]>=b[0]: raise ValueError("overlapping vintage intervals")
            valid=[x for x in versions if x[2] is not None]
            if not valid: continue
            covered+=1; revisions+=len(valid)-1
            first_diff+=abs(valid[0][2]-targets[d])>1e-8
            last_diff+=abs(valid[-1][2]-targets[d])>1e-8
            for v,e,val,h in versions:
                available=dt.datetime.combine(v+dt.timedelta(days=1),dt.time(),ZoneInfo("America/Chicago"))
                rev=hashlib.sha256(f"{sid}|{d}|{v}|{e}|{val}|FRED".encode()).hexdigest()
                missing_versions+=val is None
                rows.append(("oil_futures_curve",sid+"_ALFRED",d,rev,val,"USD/barrel","USD",available,"official_release",URL+"?series_id="+fred,h,Json({"vintage_date":str(v),"realtime_end":str(e),"pit_rule":"alfred_vintage_date_next_us_midnight","pit_grade":"A_date_vintage","source_series":fred,"not_exact_release_time":True,"tombstone":val is None})))
        log({"series":sid,"targets":len(targets),"covered":covered,"missing":len(targets)-covered,"revisions":revisions,"first_differs":first_diff,"last_differs":last_diff,"missing_versions":missing_versions})
        if covered==0: raise ValueError("no covered targets")
        with conn:
            with conn.cursor() as cur:
                execute_values(cur,"""insert into research.external_observations(dataset_id,series_id,observation_date,revision_id,value,unit,currency,available_at,availability_basis,source_uri,source_ref,payload) values %s on conflict do nothing""",rows,page_size=500)
                cur.execute("select count(*),count(distinct observation_date),count(available_at) from research.external_observations where dataset_id='oil_futures_curve' and series_id=%s",(sid+"_ALFRED",))
                log({"series":sid,"database_readback":cur.fetchone()})
                cur.execute("""update research.dataset_registry r set coverage_start=q.first,coverage_end=q.last,row_count=q.n,symbol_count=q.s,coverage_checked_at=now(),updated_at=now() from (select min(observation_date) first,max(observation_date) last,count(*) n,count(distinct series_id) s from research.external_observations where dataset_id='oil_futures_curve') q where r.dataset_id='oil_futures_curve'""")
    conn.close()
if __name__=="__main__": main()
