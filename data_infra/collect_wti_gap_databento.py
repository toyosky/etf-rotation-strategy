"""S2 WTI gap only. No public redistribution, no production use."""
import os, json, hashlib, pathlib, tempfile, math, re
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
def log(x): print(json.dumps(x,default=str),flush=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    client=db.Historical(os.environ["DATABENTO_API_KEY"])
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    with conn.cursor() as cur:
        cur.execute("select pg_try_advisory_lock(hashtext(%s))",(PREFIX,))
        if not cur.fetchone()[0]: raise RuntimeError("concurrent acquisition")
        cur.execute("select current_user,pg_database_size(current_database()),has_table_privilege(current_user,'research.oil_databento_raw_staging','INSERT,SELECT,UPDATE')")
        role,size,allowed=cur.fetchone()
        if not allowed or size>300_000_000: raise RuntimeError("private staging unavailable or DB size guard")
        cur.execute("select request_id,state,estimated_usd from research.oil_databento_raw_staging where request_id like %s",(PREFIX+"%",))
        previous={r[0]:(r[1],Decimal(r[2])) for r in cur.fetchall()}
    conn.commit()
    if any(x[0]=="started" for x in previous.values()): raise RuntimeError("prior request outcome uncertain; no automatic paid retry")
    quotes={}
    sizes={}
    for schema in SCHEMAS:
        key=PREFIX+"_"+schema
        quotes[schema]=previous[key][1] if key in previous else Decimal(str(client.metadata.get_cost(schema=schema,**BASE)))
        sizes[schema]=int(client.metadata.get_billable_size(schema=schema,**BASE))
    total=sum(quotes.values())
    log({"quotes_usd":quotes,"total_estimated_usd":total,"cap_usd":CAP,"billable_bytes":sizes,"range":BASE})
    if total>CAP or sum(sizes.values())>100_000_000: raise RuntimeError("price or data size exceeds approved acquisition scope")
    with tempfile.TemporaryDirectory() as tmp:
        files={}; hashes={}
        for schema in SCHEMAS:
            key=PREFIX+"_"+schema
            path=pathlib.Path(tmp)/(schema+".dbn.zst")
            with conn.cursor() as cur:
                cur.execute("select sha256,raw_dbn from research.oil_databento_raw_staging where request_id=%s and state='stored'",(key,))
                old=cur.fetchone()
            if old:
                data=bytes(old[1])
                if sha(data)!=old[0]: raise RuntimeError("stored raw integrity failure")
                path.write_bytes(data)
                digest=old[0]
                log({"schema":schema,"reused":True,"bytes":len(data),"sha256":digest})
            else:
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("insert into research.oil_databento_raw_staging(request_id,schema_name,request_params,estimated_usd,state) values (%s,%s,%s,%s,'started')",(key,schema,Json(BASE),quotes[schema]))
                client.timeseries.get_range(schema=schema,path=path,**BASE)
                data=path.read_bytes()
                if not data: raise RuntimeError("empty paid download")
                digest=sha(data)
                with conn:
                    with conn.cursor() as cur:
                        cur.execute("update research.oil_databento_raw_staging set raw_dbn=%s,sha256=%s,state='stored',stored_at=now() where request_id=%s",(psycopg2.Binary(data),digest,key))
                        cur.execute("select raw_dbn from research.oil_databento_raw_staging where request_id=%s",(key,))
                        if sha(bytes(cur.fetchone()[0]))!=digest: raise RuntimeError("raw readback hash mismatch")
                log({"schema":schema,"stored":True,"bytes":len(data),"sha256":digest})
            files[schema]=path;hashes[schema]=digest
        definitions=db.DBNStore.from_file(files["definition"]).to_df().reset_index()
        stats=db.DBNStore.from_file(files["statistics"]).to_df().reset_index()
        log({"definition_rows":len(definitions),"statistics_rows":len(stats),"definition_columns":list(definitions.columns),"statistics_columns":list(stats.columns)})
        # Exact outright WTI monthly symbols, no calendar spreads or options.
        defs=definitions[definitions.raw_symbol.astype(str).str.fullmatch(r"CL[FGHJKMNQUVXZ][0-9]{1,2}")].copy()
        defs=defs[defs.expiration.notna()]
        defs=defs[["instrument_id","raw_symbol","expiration"]].drop_duplicates()
        if defs.instrument_id.duplicated().any(): raise RuntimeError("ambiguous contract definitions; raw retained")
        s=stats[stats.stat_type==3].merge(defs,on="instrument_id",how="inner",validate="many_to_one")
        s=s[s.ts_ref.notna() & s.ts_recv.notna()].copy()
        s["day"]=pd.to_datetime(s.ts_ref,utc=True).dt.date
        s["expiry"]=pd.to_datetime(s.expiration,utc=True).dt.date
        s=s[(s.day>=pd.Timestamp(START).date()) & (s.day<=pd.Timestamp("2026-12-31").date()) & (s.expiry>=s.day)]
        s=s.sort_values(["day","instrument_id","ts_recv"]).drop_duplicates(["day","instrument_id"],keep="last")
        if "update_action" in s.columns: s=s[s.update_action!=2]
        s=s[s.price.notna() & (s.price.abs()<1e6)]
        if len(s)==0: raise RuntimeError("no valid settlement records; raw retained")
        s=s.sort_values(["day","expiry","instrument_id"])
        s["rank"]=s.groupby("day").cumcount()+1
        curve=s[s["rank"]<=3].copy()
        if curve.groupby("day").size().min()!=3: raise RuntimeError("incomplete first-three settlement curve; raw retained")
        rows=[]
        for r in curve.itertuples():
            sid="WTI_DB_C"+str(r.rank)
            day=r.day.isoformat()
            rev=sha(f"{PREFIX}|{sid}|{day}|{r.raw_symbol}|{r.price}|{r.ts_recv}".encode())
            rows.append((DS,sid,day,rev,float(r.price),"USD/barrel","USD","unknown",SOURCE,hashes["statistics"],Json({"contract":r.raw_symbol,"expiration":str(r.expiry),"instrument_id":int(r.instrument_id),"ts_recv":str(r.ts_recv),"ts_ref":str(r.ts_ref),"stat_flags":int(r.stat_flags) if hasattr(r,"stat_flags") else None,"definition_sha256":hashes["definition"],"statistics_sha256":hashes["statistics"],"raw_staging":PREFIX,"candidate":True})))
        with conn:
            with conn.cursor() as cur:
                execute_values(cur,"""insert into research.external_observations
                (dataset_id,series_id,observation_date,revision_id,value,unit,currency,availability_basis,source_uri,source_ref,payload)
                values %s on conflict do nothing""",rows,page_size=500)
                cur.execute("""update research.dataset_registry r set coverage_start=q.first,coverage_end=q.last,row_count=q.n,symbol_count=q.s,coverage_checked_at=now(),updated_at=now()
                from (select min(observation_date) first,max(observation_date) last,count(*) n,count(distinct series_id) s
                from research.external_observations where dataset_id=%s) q where r.dataset_id=%s""",(DS,DS))
                cur.execute("""select series_id,count(*),min(observation_date),max(observation_date) from research.external_observations where dataset_id=%s and series_id like 'WTI_DB_C%%' group by 1 order by 1""",(DS,))
                log({"database_readback":cur.fetchall()})
                cur.execute("""select a.series_id,count(*),avg(abs(a.value-b.value)),max(abs(a.value-b.value)),count(*) filter(where abs(a.value-b.value)<=0.011)
                 from research.external_observations a join research.external_observations b on a.dataset_id=b.dataset_id and a.observation_date=b.observation_date and b.series_id=replace(a.series_id,'WTI_DB_','WTI_')
                 where a.dataset_id=%s and a.series_id like 'WTI_DB_C%%' group by 1 order by 1""",(DS,))
                log({"overlap_summary_series_n_mean_abs_max_abs_within_cent":cur.fetchall()})
    conn.close()
if __name__=="__main__":
    try: main()
    except Exception as exc:
        # Do not print provider error strings, credentials, licensed values.
        log({"status":"failed","error_type":type(exc).__name__,"safe_detail":str(exc) if isinstance(exc,RuntimeError) and str(exc) in ("concurrent acquisition","private staging unavailable or DB size guard","prior request outcome uncertain; no automatic paid retry","price or data size exceeds approved acquisition scope","stored raw integrity failure","empty paid download","raw readback hash mismatch","ambiguous contract definitions; raw retained","no valid settlement records; raw retained","incomplete first-three settlement curve; raw retained") else "inspect private staging and schema metadata"})
        raise SystemExit(1)
