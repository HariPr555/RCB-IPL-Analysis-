# Project execution plan

## Phase 1 — Data ingestion (implemented in scripts/build_dataset.py)
- [x] Cricsheet IPL JSON parser for RCB matches in 2025.
- [x] Parser mapped to the published column names of the 2026 community CSV.
- [x] Normalize deliveries and derive batting, bowling, team-innings and wicket facts.
- [x] Emit a source-level data-quality summary.
- [ ] Reconcile every 2025 and 2026 RCB match against official scorecards before treating aggregates as verified.

## Phase 2 — Validation (next)
1. Compare match count, innings totals, wickets and result against official scorecards.
2. Validate extras and legal-ball calculations; review retired hurt, timed out, obstructing the field and unusual dismissal cases.
3. Check player spellings and map aliases to stable player IDs.
4. Record discrepancies in a validation log; never silently overwrite source values.

## Phase 3 — Model and Power BI
- Star schema: DimDate, DimMatch, DimTeam, DimPlayer; FactDelivery, FactBattingInnings, FactBowlingInnings, FactTeamInnings, FactWicket.
- Keep season and source/status columns on all facts.
- Add partnerships only after validating batter rotation and wicket events.
- Build overview, batting, bowling, match-by-match, phase and venue pages.

## Current limitations
- The 2026 file is community-maintained, not an official feed. Its README describes the fields and season coverage; data is labelled COMMUNITY_CSV_UNVERIFIED.
- Cricsheet is the primary structured source for 2025; retain attribution and comply with its published data licence.
- The pipeline does not infer ball speed, wagon wheels, pitch maps or fielding coordinates.
- Partnerships, player/team dimensions, and official-scorecard reconciliation are not yet automated.
