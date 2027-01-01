# S3.1 Oil PIT initial audit — 2027-01-02

Scope: existing data only, no new paid acquisition, no model fitting. Decision cutoff = 15:00 Asia/Shanghai on actual China trading date, subject to verification against production signal generation. Never use next-day opening data to build the prior close signal.

## Baseline actual database audit
22,978 rows, 17 series, all availability_basis=unknown and available_at null. COT 5016, EIA inventory 1878, spot/curve 13069, OVX 3015. No historical vintage certified. Do not fill available_at with assumed dates or ingestion time. Keep original observations and revisions intact.

## Per-source release evidence
- CFTC COT: observation date is position reporting date, not release date. Historically typically Tuesday positions released Friday 15:30 US Eastern. Holiday exceptions, reporting outages/backlogs and changing schedules require actual dated release evidence. Current official schedule may differ from historic regime. https://www.cftc.gov/MarketReports/CommitmentsofTraders/ReleaseSchedule/index.htm ; https://www.cftc.gov/MarketReports/CommitmentsofTraders/index.htm . Require historical release-date mapping and vintage checks.
- EIA WPSR: standard Wednesday 10:30 US Eastern; explicit holiday exceptions, and possible revisions. https://www.eia.gov/petroleum/supply/weekly/schedule.php . Observation week ending Friday cannot be used on that Friday; collect archived reports for actual release dates and original values.
- EIA WTI/Brent spot and C1–C3: daily observation date not guaranteed publication date. Need source-specific publication lag and revision evidence; no assumption that settlement itself equals EIA publication. Missing dates must be investigated, not fabricated.
- OVX: US session close occurs after same-date China 15:00 cutoff. Verify historical Cboe close convention, holiday/early close calendar and historical corrections; current downloaded CSV is not proven original vintage.
- Databento: retain exchange event and receive timestamps, actual contract, expiration, settlement flags and original snapshot hashes. ts_recv is historical feed receive timestamp, not proof of our own data access; historical reconstruction may use documented feed availability under explicit assumptions. Final-vintage settlements must not be backdated before correction timestamps. Confirm stat types, update semantics, trade date convention, contract rank and roll policy. Candidate C1–C3 kept separate until EIA overlap verified. No positive-only filtering (2020 negative oil prices valid).

## Gates
1. Verify raw archive hashes and coverage against official trading sessions.
2. Compare dates, prices and rolls over overlapping EIA/Databento dates. No automatic splice on mismatch.
3. Build per-observation evidence of publication, vintage and corrections; distinguish verified from conservative assumed PIT. Unknown remains null, strict as-of loader excludes it.
4. As-of join available_at <= decision cutoff (timezone aware); if no eligible value, missing, not future backfill. Keep staleness and coverage metrics. Separate sensitivity test for lag assumptions, not strict certification.
5. No S4 until accepted data subsets pass gates. S5 position mapping only after incremental prediction evidence. No production strategy changes.

This document is initial rules and audit, not completed PIT certification. No historical release mapping was written to the database in this step.
