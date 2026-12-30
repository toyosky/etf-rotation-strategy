-- Read-only quality checks. Counts do not establish point-in-time validity.
select dataset_id,status,primary_backend,coverage_start,coverage_end,row_count,pit_status,coverage_checked_at
from research.dataset_registry order by dataset_id;
select dataset_id,version,status,count(*) objects,sum(bytes) bytes,
 count(*) filter(where sha256 is null) missing_sha256
from research.dataset_partitions group by 1,2,3 order by 1,2,3;
select symbol,min(date) first_date,max(date) last_date,count(*) rows,
 count(*)-count(distinct date) duplicate_dates,
 count(*) filter(where coalesce(amount,0)<=0) missing_or_zero_amount,
 count(*) filter(where open is null or high is null or low is null or close is null
 or least(open,high,low,close)<=0 or high<greatest(open,low,close) or low>least(open,high,close)) invalid_ohlc
from public.daily_bars group by symbol order by symbol;
select d.symbol,count(*) daily_rows,count(h.premium) same_date_premium,
 count(*) filter(where h.pit_safe) marked_pit
from public.daily_bars d left join public.fund_premium_history h on d.symbol=h.symbol and d.date=h.nav_date group by 1 order by 1;
select dataset_id,count(*) observations,count(*) filter(where available_at is null) unknown_time,
 count(*) filter(where availability_basis in ('estimated','unknown')) not_strict_pit
from research.external_observations group by 1;
