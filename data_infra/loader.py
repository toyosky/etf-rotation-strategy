"""Read-only dataset catalog, PostgreSQL and verified archive loader.

No fallback across data versions, no implicit forward-fill, no credentials in code.
Connection URLs and S3 credentials are supplied via environment variables.
"""
from contextlib import contextmanager
from datetime import date, datetime
from hashlib import sha256
from io import BytesIO
import os
import re

IDENT = re.compile(r"^[a-z_][a-z0-9_]*$")
HOT = {
    "etf_daily_hfq": ("public.daily_bars", "date", "symbol"),
    "fund_premium_history": ("public.fund_premium_history", "nav_date", "symbol"),
    "fund_premium_latest": ("public.fund_premium_latest", "nav_date", "symbol"),
    "etf_minute_hot": ("public.minute_bars", "trade_date", "symbol"),
    "live_news_audits": ("public.live_news_audits", "audit_date", "target_symbol"),
    "ols_episodes_legacy": ("research.ols_episodes", "start_date", "symbol"),
    "sector_candidate_bars": ("research.sector_candidate_bars", "date", "symbol"),
}
def identifier(s):
    if not IDENT.fullmatch(s):
        raise ValueError("Invalid SQL identifier")
    return '"' + s + '"'

def dates(start, end):
    a, b = date.fromisoformat(str(start)), date.fromisoformat(str(end))
    if a > b:
        raise ValueError("start must not exceed end")
    return a, b

def sql_date_filter(column):
    # Half-open end bound also supports timestamp columns.
    c = identifier(column)
    return f"{c} >= %s::date AND {c} < (%s::date + 1)"

class DataLoader:
    def __init__(self, database_url=None):
        self.database_url = database_url or os.environ.get("ETF_DAILY_BARS_DATABASE_URL")
        if not self.database_url:
            raise RuntimeError("ETF_DAILY_BARS_DATABASE_URL required")

    @contextmanager
    def connection(self):
        import psycopg2
        url = self.database_url.replace("postgresql+psycopg2://", "postgresql://", 1)
        conn = psycopg2.connect(url, connect_timeout=10)
        try:
            conn.set_session(readonly=True)
            yield conn
        finally:
            conn.close()

    def query(self, statement, params=()):
        import psycopg2.extras
        with self.connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(statement, params)
                return [dict(r) for r in cur.fetchall()]

    def catalog(self):
        return self.query("SELECT * FROM research.dataset_registry ORDER BY dataset_id")

    def describe(self, dataset_id):
        rows = self.query("SELECT * FROM research.dataset_registry WHERE dataset_id=%s", (dataset_id,))
        if not rows:
            raise KeyError(dataset_id)
        return rows[0]

    def read_hot(self, dataset_id, start, end, symbols=None, *, exploratory=False):
        """Legacy tables lack reliable PIT; require explicit exploratory opt-in."""
        meta = self.describe(dataset_id)
        if dataset_id not in HOT or meta["primary_backend"] != "postgres":
            raise ValueError("Not an allow-listed hot table")
        if not exploratory:
            raise ValueError("Legacy hot tables are not certified PIT: set exploratory=True")
        table, dt, sym = HOT[dataset_id]
        if meta["locator"] != table:
            raise ValueError("Catalog locator mismatch")
        a,b = dates(start,end)
        where = sql_date_filter(dt)
        params = [a,b]
        if symbols is not None:
            where += " AND " + identifier(sym) + " = ANY(%s)"
            params.append(list(symbols))
        order = identifier(sym) + "," + identifier(dt)
        if dataset_id == "etf_minute_hot":
            order += ",bar_time,interval_min"
        return self.query(f"SELECT * FROM {table} WHERE {where} ORDER BY {order}", params)

    def read_daily_version(self, dataset_id, version, start, end, symbols=None, *, exploratory=False):
        """Read a frozen SQL daily version; candidate status is not PIT certification."""
        if not exploratory:
            raise ValueError("Daily versions require exploratory=True until independently certified")
        versions = {
            "etf_daily_hfq_v2": ("research.daily_hfq_versions", "research.daily_hfq_rebuild"),
            "etf_daily_bfq": ("research.daily_bfq_versions", "research.daily_bfq_rebuild"),
        }
        if dataset_id not in versions or not version:
            raise ValueError("Explicit allow-listed dataset and version required")
        status_table, table = versions[dataset_id]
        if self.describe(dataset_id)["locator"] != table:
            raise ValueError("Catalog locator mismatch")
        meta = self.query(f"SELECT status,cutoff_date FROM {status_table} WHERE version_id=%s", (version,))
        if len(meta) != 1 or meta[0]["status"] not in ("candidate", "validated"):
            raise ValueError("Version not available for research")
        a,b = dates(start,end)
        if b > meta[0]["cutoff_date"]:
            raise ValueError("End date exceeds immutable cutoff")
        q = f"SELECT * FROM {table} WHERE version_id=%s AND date BETWEEN %s AND %s"
        params = [version,a,b]
        if symbols is not None:
            q += " AND symbol=ANY(%s)"
            params.append(list(symbols))
        return self.query(q+" ORDER BY symbol,date",params)

    def read_tr_candidate(self, version, liquidity_version, start, end, symbols, *, exploratory=False, allow_unresolved=False):
        """Close-based total-return research only; synthetic OHLC are not fills.
        Never silently discard unresolved dates or symbols. Explicitly pin both versions.
        """
        if not exploratory or version != "tr_20270101_v1" or liquidity_version != "liq_20270101_v2":
            raise ValueError("Explicit known candidate versions and exploratory=True required")
        a,b=dates(start,end)
        if b > date(2026,12,29) or not symbols:
            raise ValueError("Explicit symbols and end within frozen cutoff required")
        if any(self.describe(k)["locator"] != t for k,t in [
            ("etf_daily_tr","research.daily_tr_rebuild"),
            ("etf_daily_liquidity_v2","research.daily_liquidity_v2")]):
            raise ValueError("Catalog locator mismatch")
        rows=self.query("""select t.*,l.volume,l.amount,l.status as liquidity_status,
            b.open as bfq_open,b.high as bfq_high,b.low as bfq_low,b.close as bfq_close,b.instrument_type
            from research.daily_tr_rebuild t
            join research.daily_liquidity_v2 l using(symbol,date)
            join research.daily_bfq_rebuild b using(symbol,date)
            where t.version_id=%s and l.version_id=%s and b.version_id='tencent_bfq_v1_20261229'
            and t.date between %s and %s and t.symbol=any(%s)
            order by t.symbol,t.date""",(version,liquidity_version,a,b,list(symbols)))
        if not allow_unresolved and any(r["quality_status"]!="candidate" or r["liquidity_status"].startswith("unresolved") for r in rows):
            raise ValueError("Unresolved rows present; inspect with allow_unresolved=True, not a production dataset")
        return rows

    def read_external_asof(self, dataset_id, start, end, decision_at, series=None):
        """Return latest released revision per observation, as of one cutoff.
        For a backtest call at each signal cutoff; do NOT use a single final
        cutoff for all historical decisions. Estimates and unknown times excluded.
        """
        meta = self.describe(dataset_id)
        if meta["locator"] != "research.external_observations" or meta["status"] != "active":
            raise ValueError("External dataset not active")
        if isinstance(decision_at, str):
            decision_at = datetime.fromisoformat(decision_at.replace("Z","+00:00"))
        if decision_at.tzinfo is None or decision_at.utcoffset() is None:
            raise ValueError("decision_at must include timezone")
        a,b = dates(start,end)
        params=[dataset_id,a,b,decision_at,decision_at]
        q="""SELECT DISTINCT ON (series_id,observation_date) *
        FROM research.external_observations
        WHERE dataset_id=%s AND observation_date BETWEEN %s AND %s
          AND available_at<=%s AND (revised_at IS NULL OR revised_at<=%s)
          AND availability_basis IN ('observed','official_release')"""
        if series is not None:
            q+=" AND series_id=ANY(%s)"
            params.append(list(series))
        q+=" ORDER BY series_id,observation_date,available_at DESC,revised_at DESC NULLS LAST,revision_id DESC"
        return self.query(q,params)

    def partitions(self,dataset_id,version,start,end):
        a,b=dates(start,end)
        if not version:
            raise ValueError("Explicit immutable archive version required")
        rows=self.query("""SELECT * FROM research.dataset_partitions
        WHERE dataset_id=%s AND version=%s
          AND (end_date IS NULL OR end_date>=%s)
          AND (start_date IS NULL OR start_date<=%s)
        ORDER BY object_key""",(dataset_id,version,a,b))
        if not rows:
            raise FileNotFoundError("No registered partitions")
        if any(r["status"]!="verified" or not r["sha256"] or r["bytes"] is None for r in rows):
            raise ValueError("Unverified partition: refusing read")
        return rows

    @staticmethod
    def _get_object(part):
        import boto3
        backend=part["backend"]
        prefix={"r2":"R2","supabase_storage":"SUPABASE_S3"}.get(backend)
        if not prefix:
            raise ValueError("Unsupported archive backend")
        opts={k:os.environ[f"{prefix}_{v}"] for k,v in [
            ("endpoint_url","ENDPOINT_URL"),("aws_access_key_id","ACCESS_KEY_ID"),
            ("aws_secret_access_key","SECRET_ACCESS_KEY")]}
        opts["region_name"]=os.environ.get(f"{prefix}_REGION","auto")
        client=boto3.client("s3",**opts)
        response=client.get_object(Bucket=part["bucket"],Key=part["object_key"])
        with response["Body"] as body:
            return body.read()

    def read_archive(self,dataset_id,version,start,end,symbols=None,*,exploratory=False):
        """Read exactly one verified Parquet version, no implicit merge with hot data."""
        import pandas as pd
        a,b=dates(start,end)
        meta=self.describe(dataset_id)
        if not exploratory:
            raise ValueError("Archive read is exploratory until a dataset-specific PIT reader is implemented")
        dt=meta["date_column"]
        sym=meta["symbol_column"]
        if not dt:
            raise ValueError("No declared date column")
        frames=[]
        for p in self.partitions(dataset_id,version,a,b):
            if p["format"]!="parquet":
                continue
            raw=self._get_object(p)
            if len(raw)!=p["bytes"] or sha256(raw).hexdigest()!=p["sha256"]:
                raise ValueError("Archive integrity mismatch: "+p["object_key"])
            df=pd.read_parquet(BytesIO(raw))
            if p["row_count"] is not None and len(df)!=p["row_count"]:
                raise ValueError("Archive row count mismatch")
            d=pd.to_datetime(df[dt],errors="raise").dt.date
            mask=(d>=a)&(d<=b)
            if symbols is not None:
                if not sym:
                    raise ValueError("No declared symbol column")
                mask &= df[sym].isin(symbols)
            frames.append(df.loc[mask])
        if not frames:
            raise ValueError("No verified Parquet partitions")
        return pd.concat(frames,ignore_index=True)
