#!/usr/bin/env python3
"""Sample historical high precision HFQ availability; read-only, no market-data writes."""
import json,math,statistics
from datetime import date
from pathlib import Path
from collections import defaultdict
import psycopg2
from psycopg2.extras import RealDictCursor
import tencent_daily_sync as sync
import repair_tencent_daily_liquidity as native

CASES=[
('511220','2019-04-01','2019-06-28'),('511220','2023-01-03','2023-01-31'),
('511220','2026-12-01','2026-12-25'),
('501018','2017-01-01','2017-03-31'),
('161226','2017-01-01','2017-03-31'),
('159957','2019-01-01','2019-03-31'),
('159934','2025-09-01','2025-10-31'),
('513100','2022-01-04','2022-01-31'),
('513500','2022-03-01','2022-04-15')]
def pct(n,d):return n/d if d else None
def rd(x):return round(x,8)
def on_grid(x):return abs(x*100-round(x*100))<1e-7
def summary(old,source):
    days=sorted(set(old)&set(source))
    if not days:return {'matched':0}
    rs=[old[d]['close']/source[d][5] for d in days]
    scale=statistics.median(rs)
    errors=[abs(old[d]['close']-scale*source[d][5]) for d in days]
    # Approximate old precision after a common scale. Not proof of full adjustment correctness.
    ret=[]
    for a,b in zip(days,days[1:]):
        ret.append(abs(math.log(old[b]['close']/old[a]['close'])-math.log(source[b][5]/source[a][5])))
    return {'matched':len(days),'old_2dp':sum(on_grid(old[d]['close']) for d in days),'source_2dp':sum(on_grid(source[d][5]) for d in days),'old_to_source_scale_median':rd(scale),'scale_min':rd(min(rs)),'scale_max':rd(max(rs)),'within_old_half_cent_after_scaling':sum(x<=.005001 for x in errors),'return_log_diff_gt_0_5pct':sum(x>.005 for x in ret),'max_return_log_diff':rd(max(ret)) if ret else None,'examples':[{'date':str(d),'old_close':old[d]['close'],'source_close':source[d][5]} for d in days[:3]]}
def main():
    universe={r['symbol']:r for r in sync.load_universe(Path(__file__).with_name('tencent_daily_universe.csv'))}
    with psycopg2.connect(sync.database_url(),connect_timeout=30) as conn:
        conn.set_session(readonly=True)
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("select symbol,date,close,open,high,low from public.daily_bars where symbol=any(%s)",(sorted({x[0] for x in CASES}),))
            old=defaultdict(dict)
            for r in cur.fetchall():old[r['symbol']][r['date']]=r
    results=[]
    for s,a,b in CASES:
        lo,hi=date.fromisoformat(a),date.fromisoformat(b);row=universe[s];base={d:r for d,r in old[s].items() if lo<=d<=hi};rec={'symbol':s,'start':a,'end':b,'old_rows':len(base)}
        for key,fn in [('westock_hfq',lambda: {r[1]:r for r in sync.normalize(sync.run_westock([row['tencent_symbol']],lo,hi,2),[row['tencent_symbol']],{s:row['instrument_type']},date.today()) if lo<=r[1]<=hi}),('native_hfq',lambda:native.fetch(row,lo,hi,'hfq')),('native_bfq',lambda:native.fetch(row,lo,hi,'bfq'))]:
            try:rec[key]=summary(base,fn())
            except Exception as e:rec[key]={'error_type':type(e).__name__}
        results.append(rec);print('SOURCE_PROBE '+json.dumps(rec,ensure_ascii=False),flush=True)
    Path('daily-price-source-probe.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
