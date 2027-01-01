"""S2 only. Never log credential-bearing URLs or exception text."""
import os, json, hashlib, datetime as dt, pathlib, math
import requests, psycopg2
from psycopg2.extras import execute_values, Json
OUT=pathlib.Path("oil-provider-output")
OUT.mkdir(exist_ok=True)
START="2015-01-01"
END=dt.date.today().isoformat()
SOURCES=[
 ("oil_inventory","US_COMMERCIAL_CRUDE_EX_SPR","WCESTUS1","weekly","thousand_barrels",None),
 ("oil_inventory","CUSHING_CRUDE","W_EPC0_SAX_YCUOK_MBBL","weekly","thousand_barrels",None),
 ("oil_inventory","US_CRUDE_PRODUCTION","WCRFPUS2","weekly","thousand_barrels/day",None),
 ("oil_futures_curve","WTI_SPOT","RWTC","daily","USD/barrel","USD"),
 ("oil_futures_curve","BRENT_SPOT","RBRTE","daily","USD/barrel","USD"),
 ("oil_futures_curve","WTI_C1","RCLC1","daily","USD/barrel","USD"),
 ("oil_futures_curve","WTI_C2","RCLC2","daily","USD/barrel","USD"),
 ("oil_futures_curve","WTI_C3","RCLC3","daily","USD/barrel","USD"),
 ("oil_futures_curve","WTI_C4","RCLC4","daily","USD/barrel","USD"),
]
def eia():
    key=os.getenv("EIA_API_KEY")
    print("EIA_SECRET_PRESENT="+str(bool(key)),flush=True)
    if not key: return []
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    summary=[]
    for ds,sid,code,freq,unit,currency in SOURCES:
        legacy="PET."+code+(".W" if freq=="weekly" else ".D")
        url="https://api.eia.gov/v2/seriesid/"+legacy
        entry={"dataset":ds,"series":sid,"source":url}
        try:
            data=[]; pages=[]; offset=0
            while True:
                resp=requests.get(url,params={"api_key":key,"start":START,"end":END,"length":1000,"offset":offset},timeout=30)
                entry["http"]=resp.status_code
                resp.raise_for_status()
                payload=resp.json()["response"]
                chunk=payload["data"]
                pages.append(resp.content.decode("utf-8").replace(key,"[REDACTED]"))
                data.extend(chunk)
                total=int(payload.get("total",len(data)))
                if len(data)>=total: break
                if not chunk or len(pages)>=30: raise ValueError("pagination incomplete")
                offset+=len(chunk)
            entry["api_rows"]=len(data)
            entry["fields"]=sorted(data[0].keys()) if data else []
            entry["source_series_values"]=sorted({str(x.get("series")) for x in data})[:10]
            entry["period_example"]=str(data[0].get("period")) if data else None
            raw=json.dumps({"sanitized_response_pages":pages},ensure_ascii=False).encode()

            digest=hashlib.sha256(raw).hexdigest()
            (OUT/(sid+"_"+digest[:16]+".json")).write_bytes(raw)
            rows=[]; seen=set()
            for x in data:
                day=dt.date.fromisoformat(x["period"]).isoformat()
                if not START<=day<=END: continue
                if x.get("series") not in (code,legacy): raise ValueError("series mismatch")
                try: v=float(x["value"])
                except (TypeError,ValueError): continue
                if not math.isfinite(v): continue
                if ds=="oil_inventory" and v<0: raise ValueError("negative inventory")
                if day in seen: raise ValueError("duplicate day")
                seen.add(day)
                rev=hashlib.sha256(f"eia_api|{sid}|{day}|{v:.17g}".encode()).hexdigest()
                rows.append((ds,sid,day,rev,v,unit,currency,"unknown",url,digest,Json({"snapshot_sha256":digest,"historical_vintage":"unknown","source_series":legacy,"source_units":x.get("units")})))
            if not rows: raise ValueError("empty")
            with conn:
                with conn.cursor() as cur:
                    execute_values(cur,"""insert into research.external_observations
                    (dataset_id,series_id,observation_date,revision_id,value,unit,currency,availability_basis,source_uri,source_ref,payload)
                    values %s on conflict do nothing""",rows,page_size=500)
                    cur.execute("""update research.dataset_registry r set status='active',pit_status='unverified',
                    coverage_start=q.first,coverage_end=q.last,row_count=q.n,symbol_count=q.s,
                    coverage_checked_at=now(),updated_at=now()
                    from (select min(observation_date) first,max(observation_date) last,count(*) n,count(distinct series_id) s
                    from research.external_observations where dataset_id=%s) q where r.dataset_id=%s and r.pit_status in ('unknown','unverified')""",(ds,ds))
                    cur.execute("select count(*) from research.external_observations where dataset_id=%s and series_id=%s and source_ref=%s",(ds,sid,digest))
                    readback=cur.fetchone()[0]
            entry.update(status="collected_unverified_pit",rows=len(rows),first=min(seen),last=max(seen),sha256=digest,bytes=len(raw),readback_snapshot_rows=readback,archive="artifact_only")
        except Exception as exc:
            conn.rollback()
            entry.update(status="failed",error=type(exc).__name__,detail=str(exc)[:100] if isinstance(exc,ValueError) and str(exc) in ("pagination incomplete","series mismatch","empty","duplicate day","negative inventory") else "inspect safe fields")
        summary.append(entry)
        print(json.dumps(entry),flush=True)
    conn.close()
    return summary
def bento_error(exc):
    # Only fixed categories and numeric HTTP status; no provider text or URLs.
    msg=str(exc).lower()
    category=next((label for label,terms in [("authentication",("invalid api key","unauthorized","authentication","401")),("permission",("forbidden","not entitled","permission","403")),("billing",("billing","payment","credit","402")),("dataset",("dataset","404")),("rate_limit",("429","rate limit"))] if any(t in msg for t in terms)),"other")
    return {"type":type(exc).__name__,"category":category,"http_status":next((n for n in (400,401,402,403,404,422,429,500,503) if str(n) in msg),None)}
def databento():
    key=os.getenv("DATABENTO_API_KEY")
    print("DATABENTO_SECRET_PRESENT="+str(bool(key)),flush=True)
    if not key: return []
    import databento as db
    client=db.Historical(key)
    out=[]
    try:
        print(json.dumps({"databento_datasets":[str(s) for s in client.metadata.list_datasets()]}),flush=True)
    except Exception as exc:
        print(json.dumps({"databento_list_error":bento_error(exc)}),flush=True)
    for dataset in ["GLBX.MDP3","IFEU.IMPACT"]:
        entry={"dataset":dataset}
        try:
            bounds=client.metadata.get_dataset_range(dataset=dataset)
            entry["coverage"]=bounds
            schemas=client.metadata.list_schemas(dataset=dataset)
            entry["schemas"]=[str(s) for s in schemas]
            entry["status"]="metadata_ok"
            if dataset=="GLBX.MDP3":
                for schema in ("ohlcv-1d","definition","statistics"):
                    try:
                        cost=client.metadata.get_cost(dataset=dataset,symbols=["CL.FUT"],stype_in="parent",schema=schema,start=START,end=END)
                        entry["estimated_"+schema+"_USD"]=float(cost)
                    except Exception as exc: entry["estimate_"+schema+"_error"]=bento_error(exc)
            else:
                entry["note"]="ICE symbol mapping not assumed; metadata only"
        except Exception as exc: entry.update(status="failed",error=bento_error(exc))
        out.append(entry)
        print(json.dumps(entry,default=str),flush=True)
    return out
if __name__=="__main__":
    manifest={"eia":eia(),"databento":databento(),"paid_download":False}
    (OUT/"manifest.json").write_text(json.dumps(manifest,indent=2,default=str))
