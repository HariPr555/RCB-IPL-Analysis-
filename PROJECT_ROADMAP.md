# Project execution plan

## Phase 1 — Ingestion and table generation
- [x] Parse Cricsheet IPL JSON for RCB matches in 2025.
- [x] Parse the published 2026 community CSV.
- [x] Generate delivery, batting, bowling, team-innings and wicket facts.
- [x] Generate observed player/team dimensions and RCB partnership stands.
- [x] Publish generated data through GitHub Actions artifacts.

## Phase 2 — Validation
- [x] Structural checks for duplicate delivery keys, negative runs and missing match IDs.
- [x] Reconcile 2026 source cumulative scores with delivery-derived runs/wickets (32/32 in inspected artifact).
- [x] Reconcile partnership runs to RCB innings totals (31/31 RCB batting innings in inspected artifact).
- [x] Flag pair-continuity anomalies (0 in 191 generated stands in inspected artifact).
- [ ] Validate batter balls faced, bowler runs, bowler wickets, extras and legal balls against independent scorecards.
- [ ] Reconcile every 2025 and 2026 RCB match against official IPL scorecards.
- [ ] Build explicit player alias mappings; do not automatically merge ambiguous names.
- [ ] Maintain a discrepancy log with source value, official value, resolution and reviewer.

## Phase 3 — Power BI model
- [ ] Normalize a conformed DimMatch and DimDate across both seasons.
- [ ] Stabilize player/team keys and add role-playing dimensions for batter, bowler, batting team and bowling team.
- [x] Add starter DAX measures for runs, strike rate, economy, wickets, dots and partnerships.
- [ ] Validate every DAX measure against source scorecards and innings tables.
- [ ] Build overview, batting, bowling, match-by-match, phase, venue and partnership report pages.

## Current trust limitations
- 2025 source status remains `PRIMARY_OPEN_DATA_PARSED`, not independently scorecard-verified.
- 2026 source status remains `COMMUNITY_CSV_UNVERIFIED`; internal score reconciliation does not make it official.
- Player IDs are currently build-local source-label IDs; alias resolution and long-term key stability are outstanding.
- Partnership stands are derived from delivery sequence and need independent scorecard validation.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are unavailable from the current sources.
