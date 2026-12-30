-- Explicit manual inventory refresh; no market-data changes.
update research.dataset_registry r set
 coverage_start=s.lo,coverage_end=s.hi,row_count=s.n,symbol_count=s.syms,
 coverage_checked_at=now(),updated_at=now()
from (
 select 'etf_daily_hfq' id,min(date) lo,max(date) hi,count(*) n,count(distinct symbol) syms from public.daily_bars
 union all select 'fund_premium_history',min(nav_date),max(nav_date),count(*),count(distinct symbol) from public.fund_premium_history
 union all select 'fund_premium_latest',min(nav_date),max(nav_date),count(*),count(distinct symbol) from public.fund_premium_latest
 union all select 'etf_minute_hot',min(trade_date),max(trade_date),count(*),count(distinct symbol) from public.minute_bars
 union all select 'live_news_audits',min(audit_date),max(audit_date),count(*),count(distinct target_symbol) from public.live_news_audits
 union all select 'ols_episodes_legacy',min(start_date)::date,max(start_date)::date,count(*),count(distinct symbol) from research.ols_episodes
 union all select 'sector_candidate_bars',min(date),max(date),count(*),count(distinct symbol) from research.sector_candidate_bars
 union all select 'instrument_metadata',null::date,null::date,count(*),count(distinct symbol) from public.instrument_metadata
) s where r.dataset_id=s.id;
update research.dataset_registry r set coverage_start=s.lo,coverage_end=s.hi,
 row_count=s.n,symbol_count=s.syms,coverage_checked_at=now(),updated_at=now()
from (select dataset_id,min(observation_date) lo,max(observation_date) hi,count(*) n,count(distinct series_id) syms from research.external_observations group by dataset_id) s
where r.dataset_id=s.dataset_id and r.locator='research.external_observations';
-- Status changes are separate, require explicit source/PIT acceptance.
