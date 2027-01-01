import os, json, hashlib, tempfile, pathlib
import numpy as np
import pandas as pd
import boto3, databento as db, psycopg2
from bisect import bisect_right
def log(x): print(json.dumps(x,default=str),flush=True)
def main():
    conn=psycopg2.connect(os.environ["ETF_DAILY_BARS_DATABASE_URL"].replace("postgresql+psycopg2://","postgresql://",1),connect_timeout=15)
    with conn.cursor() as cur:
        cur.execute("""select object_key,sha256 from research.dataset_partitions where dataset_id='oil_futures_curve' and version='wti_gap_20240318_20270101_v1' and status='verified' and object_key like '%/statistics.dbn.zst'""")
        key,h=cur.fetchone()
        cur.execute("""select observation_date,series_id,(payload->>'instrument_id')::bigint,value,available_at from research.external_observations where series_id in ('WTI_DB_C1','WTI_DB_C2','WTI_DB_C3') order by 1,2""")
        targets=cur.fetchall()
        cur.execute("""select date,count(distinct symbol) from public.daily_bars where date between '2024-03-18' and '2026-12-31' and symbol in ('518880','159915','513100','511220','159981') group by date having count(distinct symbol)>=2 order by date""")
        cal=cur.fetchall()
    conn.close()
    assert len(targets)==2106 and len(cal)>600
    dates=[r[0] for r in cal]
    log({"calendar_basis":"observed dates with >=2 of 5 core ETFs","china_dates":len(dates),"first":dates[0],"last":dates[-1],"weekend_dates":sum(d.weekday()>4 for d in dates)})
    assert not any(d.weekday()>4 for d in dates)
    ids={r[2] for r in targets}
    wanted={(r[0],r[2]) for r in targets}
    s3=boto3.client("s3",endpoint_url=os.environ["R2_ENDPOINT_URL"],aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],region_name="auto")
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/"statistics.dbn.zst"
        s3.download_file("etf-investment-research",key,str(p))
        with open(p,"rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==h
        parts=[]
        for chunk in db.DBNStore.from_file(p).to_df(count=200000,map_symbols=False):
            s=chunk.reset_index()
            s=s[(s.stat_type==3)&s.instrument_id.isin(ids)&s.ts_ref.notna()&s.ts_recv.notna()].copy()
            if not len(s): continue
            s["day"]=pd.to_datetime(s.ts_ref,utc=True).dt.date
            s=s[[ (d,i) in wanted for d,i in zip(s.day,s.instrument_id)]]
            if len(s): parts.append(s[["day","instrument_id","ts_recv","price","update_action","stat_flags","sequence"]])
        s=pd.concat(parts,ignore_index=True)
    s=s.sort_values(["ts_recv","sequence"],kind="stable")
    groups=dict(tuple(s.groupby(["day","instrument_id"])))
    rows=[]
    for day,sid,i,stored,stored_time in targets:
        g=groups[(day,i)]
        g=g[(g.stat_flags.astype(int)&8)==0] # exclude intraday settlements
        events=[]
        for r in g.itertuples():
            if r.update_action==2: events.append((r.ts_recv,None,False))
            elif r.update_action==1 and pd.notna(r.price) and abs(r.price)<100000:
                events.append((r.ts_recv,float(r.price),bool(int(r.stat_flags)&1)))
        valid=[e for e in events if e[1] is not None]
        if not valid: raise ValueError("missing end-of-day settlement")
        first=valid[0]; last=events[-1]
        final=[e for e in valid if e[2]]
        stable=None
        for e in reversed(events):
            if e[1] is None or abs(e[1]-stored)>1e-8: break
            stable=e[0]
        j=bisect_right(dates,day)
        cutoff=pd.Timestamp(dates[j]).tz_localize("Asia/Shanghai")+pd.Timedelta(hours=15) if j<len(dates) else None
        eligible=[e for e in events if cutoff is not None and e[0]<=cutoff]
        at=eligible[-1] if eligible else None
        rows.append({"day":day,"sid":sid,"first":first[0],"first_price":first[1],"last":last[0],"last_price":last[1],"stored":stored,"stable":stable,"first_final":final[0][0] if final else pd.NaT,"has_final":bool(final),"cutoff":cutoff,"at_price":at[1] if at else np.nan,"at_final":at[2] if at else False,"deletes":sum(e[1] is None for e in events),"message_count":len(events)})
    a=pd.DataFrame(rows)
    a["first_changed"]=(a.first_price-a.stored).abs()>1e-8
    a["last_match"]=(a.last_price-a.stored).abs()<=1e-8
    b=a[a.cutoff.notna()].copy()
    b["missing_at_cutoff"]=b.at_price.isna()
    b["different_at_cutoff"]=(b.at_price-b.stored).abs()>1e-8
    b["last_late"]=b["last"]>b.cutoff
    b["stable_late"]=b.stable.isna()|(b.stable>b.cutoff)
    b["first_final_late"]=b.first_final.isna()|(b.first_final>b.cutoff)
    log({"raw_target_messages":len(s),"contract_days":len(a),"first_changed":int(a.first_changed.sum()),"first_changed_max_abs":float((a.first_price-a.stored).abs().max()),"last_mismatch":int((~a.last_match).sum()),"without_final_flag":int((~a.has_final).sum()),"deletes":int(a.deletes.sum()),"cutoff_contract_days":len(b),"missing_at_cutoff":int(b.missing_at_cutoff.sum()),"different_at_cutoff":int(b.different_at_cutoff.sum()),"last_late":int(b.last_late.sum()),"stable_late":int(b.stable_late.sum()),"first_final_late":int(b.first_final_late.sum()),"at_cutoff_max_abs":float((b.at_price-b.stored).abs().max())})
    d=b.groupby("day")[["missing_at_cutoff","different_at_cutoff","last_late","stable_late","first_final_late"]].any()
    log({"curve_days":len(d),"days_any":{k:int(v) for k,v in d.sum().items()},"excluded_end_days":int(a.day.nunique()-len(d))})
    actual=b.pivot(index="day",columns="sid",values="at_price")
    latest=b.pivot(index="day",columns="sid",values="stored")
    for k1,k2 in [("WTI_DB_C1","WTI_DB_C2"),("WTI_DB_C1","WTI_DB_C3")]:
        x=actual[k1]-actual[k2]; y=latest[k1]-latest[k2]; delta=(x-y).abs().dropna()
        log({"spread":k1+"-"+k2,"valid_days":len(delta),"changed_days":int((delta>1e-8).sum()),"max_abs_error":float(delta.max()),"sign_change_days":int(((np.sign(x)!=np.sign(y))&x.notna()&y.notna()).sum())})
    # Fixed final contract IDs used for timing diagnostics only; not a full as-of contract selection proof.
if __name__=="__main__": main()
