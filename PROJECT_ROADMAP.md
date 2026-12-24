# Project execution plan

## Phase 1 — Ingestion and conformed tables
- [x] Parse 2025 RCB matches from Cricsheet IPL JSON.
- [x] Parse 2026 RCB matches from the community-maintained ball-by-ball CSV.
- [x] Preserve source name and data status on delivery and match records.
- [x] Capture Cricsheet actual-delivery labels separately from unique delivery-row sequence.
- [x] Generate delivery, batting, bowling, team-innings, wicket-event and partnership facts.
- [x] Create deterministic player/team keys, conformed match keys and a date dimension.
- [x] Add explicit player alias overrides and a review register for unmapped source labels.
- [x] Add field-level availability with record-grain-aware coverage.
- [x] Generate innings-level and player-level official scorecard reconciliation templates.
- [x] Validate player/team/match foreign keys and dimension key uniqueness.
- [x] Publish generated tables as a GitHub Actions artifact.

## Phase 2 — Automated internal validation
- [x] Structural checks: duplicate delivery keys, negative runs and missing match IDs.
- [x] Reconcile batting runs and balls faced to delivery rows by season.
- [x] Reconcile bowler runs conceded, legal balls and credited wickets to delivery rows by season.
- [x] Reconcile wicket-event fact rows to dismissal flags.
- [x] Reconcile RCB partnership runs to RCB innings totals and flag pair continuity anomalies.
- [x] Reconcile 2026 cumulative source scores to derived innings runs/wickets.
- [x] Create a partial official IPLT20 match-centre reference register (4 references for 2025 and 9 for 2026); all entries remain SOURCE_LOCATED_NOT_RECONCILED.
- [x] Independently compare the 2026 final scorecard: team totals match, but RCB player batting figures and innings balls/overs fail reconciliation; discrepancy log added.
- [ ] Independently reconcile remaining match and player scorecards against official IPL scorecards.
- [ ] Investigate and correct 2026 community-source player batting and delivery-level discrepancies before trusting 2026 player performance measures.
- [ ] Review remaining unmapped player labels and document any further aliases with evidence.
- [ ] Validate unusual dismissals, penalties, super overs, forfeits and other edge cases against scorecards.

## Phase 3 — Power BI model and report
- [x] Generate DimDate, DimMatch_RCB, DimPlayer and DimTeam.
- [x] Add season-qualified match keys and stable player/team IDs to fact tables.
- [x] Create starter DAX measures for batting, bowling, phase, results, partnerships and source-aware boundaries.
- [x] Document relationships, role-playing dimensions, metric definitions and report pages.
- [ ] Import generated CSVs into Power BI Desktop and configure the relationships.
- [ ] Validate all measures in Power BI against the CSV validation outputs and scorecards.
- [ ] Build and save the final PBIX report.
- [ ] Publish the report with visible source and verification-status disclosures.

## Current source and coverage limitations
- 2025 remains `PRIMARY_OPEN_DATA_PARSED`: structured Cricsheet data, not independently official-scorecard verified.
- 2026 remains `COMMUNITY_CSV_UNVERIFIED`: cumulative source scores reconcile internally, but independent scorecard verification is outstanding.
- The current 2026 source does not provide a non-boundary flag, match winner/toss/player-of-match fields or fielder names. Boundary metrics and result analysis must show unavailable coverage rather than infer values.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are not included in the selected sources.
- Player aliases are merged only when explicitly listed in `data/mappings/player_aliases.csv`; remaining source labels stay separate.
