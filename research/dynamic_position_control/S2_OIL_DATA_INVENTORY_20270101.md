# S2 oil external information inventory — 2027-01-01

Scope: acquisition and management only. User decided not to acquire the full paid Databento history due to cost. No paid download authorized or performed; no new schedule, no production changes, no prediction/position optimization.

## Actual database readback
Supabase ETF_daily_bars, project gsyziuzezmmnvgdoazkg, research.external_observations. Registry: research.dataset_registry. 22,978 observation revisions across 17 series; each series count equals count(distinct observation_date). All 22,978 available_at values null; all four populated registries active/unverified. Basic inventory, not S3 certification.

| Dataset | Series | Rows | First date | Last date | Unit |
|---|---|---:|---|---|---|
| oil_iv | OVX_CLOSE | 3015 | 2015-01-02 | 2026-12-31 | index_points |
| oil_cot | WTI_NYMEX_MM_LONG | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_MM_SHORT | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_MM_SPREAD | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_OI | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_PROD_LONG | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_PROD_SHORT | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_SWAP_LONG | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_cot | WTI_NYMEX_SWAP_SHORT | 627 | 2015-01-06 | 2026-12-28 | contracts |
| oil_inventory | US_COMMERCIAL_CRUDE_EX_SPR | 626 | 2015-01-02 | 2026-12-25 | thousand_barrels |
| oil_inventory | CUSHING_CRUDE | 626 | 2015-01-02 | 2026-12-25 | thousand_barrels |
| oil_inventory | US_CRUDE_PRODUCTION | 626 | 2015-01-02 | 2026-12-25 | thousand_barrels/day |
| oil_futures_curve | WTI_SPOT | 3011 | 2015-01-02 | 2026-12-29 | USD/barrel |
| oil_futures_curve | BRENT_SPOT | 3047 | 2015-01-02 | 2026-12-29 | USD/barrel |
| oil_futures_curve | WTI_C1 | 2337 | 2015-01-02 | 2024-04-05 | USD/barrel |
| oil_futures_curve | WTI_C2 | 2337 | 2015-01-02 | 2024-04-05 | USD/barrel |
| oil_futures_curve | WTI_C3 | 2337 | 2015-01-02 | 2024-04-05 | USD/barrel |

Totals: oil_iv 3015; oil_cot 5016; oil_inventory 1878; oil_futures_curve 13069 (6058 spot + 7011 futures). Spot is not a futures curve. Sources: Cboe OVX historical CSV; CFTC public reporting 72hh-3qpy WTI code 067651; EIA v2 seriesid API. Source_uri, source_ref, revision_id, payload retained per observation. No imputation or PIT promotion.

## Collection trail
- [Initial collection](https://github.com/toyosky/etf-rotation-strategy/actions/runs/53141098345)
- [OVX repair](https://github.com/toyosky/etf-rotation-strategy/actions/runs/53141234177)
- [EIA provider validation](https://github.com/toyosky/etf-rotation-strategy/actions/runs/53154034182)
- [EIA pagination repair](https://github.com/toyosky/etf-rotation-strategy/actions/runs/53154595302)
- [Databento metadata probe](https://github.com/toyosky/etf-rotation-strategy/actions/runs/53155976791)

Collectors: data_infra/collect_oil_s2.py and data_infra/collect_oil_eia_databento.py. Credentials in repository Actions Secrets only, no values in repository. EIA and Databento authenticated. Raw snapshots in Actions artifacts (30-day retention); EIA paginated response envelopes sanitized to remove key before hashing. R2 permanent archive/readback not completed; registry archive_locator is intended destination, not proof of object existence. Existing deduplicated revisions retain original source_ref; zero readback under new snapshot hash is not proof of loss, but snapshot-to-observation provenance needs reconciliation. DataLoader strict external as-of reads exclude unknown availability.

## Gaps and cost decisions
- WTI_C4: EIA read timeout, not acquired. EIA C1–C3 end 2024-04-05, subsequent period absent. Brent futures curve not acquired.
- Databento GLBX.MDP3 dataset metadata coverage from 2010-06-06, IFEU.IMPACT from 2018-12-23. CL.FUT 2015–2026 estimates OHLCV $6.7162, definition $11.1286, statistics $5.9557; total $23.8005. Metadata only, no actual history downloaded; account credit unverified. Full paid download deferred by user on cost grounds, not a claim of permanent impossibility.
- CVOL/DownVar/UpVar/skew, option chains and 501018 historical fund holdings not acquired. oil_fund_holdings remains planned. No fabricated substitute.
- S2 not fully complete under original scope. Freeze current acquired inventory as an initial candidate; do not use incomplete curve outside coverage or extrapolate. Next S3 should independently audit units/source/holiday gaps/negative oil prices, official release and vintage evidence, cross-source consistency, and archive integrity. No S4 until quality/PIT gate passes. No production changes.
