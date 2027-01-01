import os, re, json, hashlib, tempfile, pathlib
import boto3, databento as db, pandas as pd, psycopg2
from psycopg2.extras import execute_values, Json
DS="oil_futures_curve"
VERSION="wti_gap_20240318_20270101_v1"
BUCKET="etf-investment-research"
def log(x): print(json.dumps(x,default=str),flush=True)
def digest(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def main():
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    with tempfile.TemporaryDirectory() as tmp:
        files={}; hashes={}
        with conn.cursor() as cur:
            cur.execute("select object_key,sha256 from research.dataset_partitions where dataset_id=%s and version=%s and status='verified'",(DS,VERSION))
            for key,h in cur.fetchall():
                schema=key.split("/")[-1].split(".")[0]
                p=pathlib.Path(tmp)/(schema+".dbn.zst")
                s3.download_file(BUCKET,key,str(p))
                assert digest(p)==h
                files[schema]=p;hashes[schema]=h
        assert set(files)=={"definition","statistics"}
        defs=[]
        for i,d in enumerate(db.DBNStore.from_file(files["definition"]).to_df(count=200000,map_symbols=False)):
            d=d.reset_index()
            if i==0: log({"definition_columns":list(d.columns)})
            d=d[d.raw_symbol.astype(str).str.fullmatch(r"CL[FGHJKMNQUVXZ][0-9]{1,2}") & d.expiration.notna()]
            defs.append(d[["instrument_id","raw_symbol","expiration"]].drop_duplicates())
        defs=pd.concat(defs,ignore_index=True).drop_duplicates()
        ambiguous=defs[defs.instrument_id.duplicated(False)]
        log({"outright_contracts":len(defs),"ambiguous_ids":int(ambiguous.instrument_id.nunique())})
        if len(ambiguous): raise ValueError("ambiguous instrument identity")
        ids=set(defs.instrument_id)
        parts=[]
        for i,s in enumerate(db.DBNStore.from_file(files["statistics"]).to_df(count=200000,map_symbols=False)):
            s=s.reset_index()
            if i==0: log({"statistics_columns":list(s.columns),"stat_types":sorted(s.stat_type.unique().tolist())})
            s=s[s.instrument_id.isin(ids) & s.stat_type.isin([3,9])].copy()
            if len(s): parts.append(s[["instrument_id","stat_type","ts_ref","ts_recv","price","quantity","update_action","stat_flags"]])
        s=pd.concat(parts,ignore_index=True).merge(defs,on="instrument_id",validate="many_to_one")
        s=s[s.ts_ref.notna() & s.ts_recv.notna()].copy()
        s["day"]=pd.to_datetime(s.ts_ref,utc=True).dt.date
        s["expiry"]=pd.to_datetime(s.expiration,utc=True).dt.date
        s=s[(s.day>=pd.Timestamp("2024-03-18").date()) & (s.day<=pd.Timestamp("2026-12-31").date()) & (s.expiry>=s.day)]
        s=s.sort_values("ts_recv").drop_duplicates(["day","instrument_id","stat_type"],keep="last")
        s=s[s.update_action!=2]
        p=s[(s.stat_type==3)&s.price.notna()&(s.price.abs()<100000)].copy()
        p=p.sort_values(["day","expiry","instrument_id"])
        p["rank"]=p.groupby("day").cumcount()+1
        p=p[p["rank"]<=3]
        counts=p.groupby("day").size()
        log({"candidate_days":len(counts),"incomplete_days":int((counts!=3).sum()),"first":min(counts.index),"last":max(counts.index)})
        p=p[p.day.isin(counts[counts==3].index)]
        rows=[]
        for r in p.itertuples():
            sid="WTI_DB_C"+str(r.rank); day=r.day.isoformat()
            payload={"contract":r.raw_symbol,"expiration":str(r.expiry),"instrument_id":int(r.instrument_id),"ts_recv":str(r.ts_recv),"ts_ref":str(r.ts_ref),"stat_flags":int(r.stat_flags),"definition_sha256":hashes["definition"],"candidate":True,"method":"earliest_expiry_with_settlement_v1"}
            rev=hashlib.sha256(f"{sid}|{day}|{r.raw_symbol}|{r.price}|{r.ts_recv}".encode()).hexdigest()
            rows.append((DS,sid,day,rev,float(r.price),"USD/barrel","USD","unknown","https://databento.com/docs/schemas-and-data-formats/statistics",hashes["statistics"],Json(payload)))
        assert len(rows)>1800
        with conn:
            with conn.cursor() as cur:
                execute_values(cur,"""insert into research.external_observations (dataset_id,series_id,observation_date,revision_id,value,unit,currency,availability_basis,source_uri,source_ref,payload) values %s on conflict do nothing""",rows,page_size=500)
                cur.execute("""update research.dataset_registry r set coverage_start=q.first,coverage_end=q.last,row_count=q.n,symbol_count=q.s,coverage_checked_at=now(),updated_at=now() from (select min(observation_date) first,max(observation_date) last,count(*) n,count(distinct series_id) s from research.external_observations where dataset_id=%s) q where r.dataset_id=%s""",(DS,DS))
                cur.execute("select series_id,count(*),min(observation_date),max(observation_date) from research.external_observations where dataset_id=%s and series_id like 'WTI_DB_C%%' group by 1 order by 1",(DS,))
                log({"readback":cur.fetchall()})
                cur.execute("""select a.series_id,count(*),avg(abs(a.value-b.value)),max(abs(a.value-b.value)),count(*) filter(where abs(a.value-b.value)<=0.011) from research.external_observations a join research.external_observations b on a.dataset_id=b.dataset_id and a.observation_date=b.observation_date and b.series_id=replace(a.series_id,'WTI_DB_','WTI_') where a.dataset_id=%s and a.series_id like 'WTI_DB_C%%' group by 1 order by 1""",(DS,))
                log({"overlap_n_mean_abs_max_abs_within_cent":cur.fetchall()})
        conn.close()
if __name__=="__main__":
    main()
