# Project execution plan

## Phase 1 — Ingestion and conformed tables
- [x] Parse 2025 RCB matches from Cricsheet IPL JSON.
- [x] Replace the 2026 community CSV with Cricsheet IPL JSON as the primary source for both seasons.
- [x] Quarantine the 2026 community CSV after official-final player-scorecard mismatches.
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
- [x] Partially reconcile the 2026 Final against the official IPLT20 scorecard: both innings totals and all 7 RCB batting runs/balls match Cricsheet.
- [ ] Reconcile remaining 2026 Final player figures (GT batting and RCB bowling) and the other 30 RCB matches.
- [x] Create an official IPLT20 match-centre reference register (4 references for 2025 and 9 for 2026); three matches now have documented partial reconciliation and the remaining references are still pending.
- [x] Identify the community CSV final mismatch, quarantine it, and verify the replacement Cricsheet final's RCB batting figures and innings totals against IPLT20.
- [x] Partially reconcile 2025 Match 1 (KKR vs RCB): both innings totals and all 5 RCB batter runs/balls match the official IPLT20 scorecard; RCB bowling figures and KKR batting player rows remain pending.
- [x] Partially reconcile 2025 Match 20 (MI vs RCB): both innings totals and all 5 RCB bowling overs/runs-conceded/wickets match the official IPLT20 scorecard; both teams' batting player rows remain pending.
- [ ] Independently reconcile remaining match and player scorecards against official IPL scorecards.
- [x] Investigate the 2026 community-source mismatch and remove that source from the active model; retain its discrepancy log for audit.
- [ ] Review the 165 remaining unmapped player labels and document further aliases only where scorecard or roster evidence supports them.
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
- Both seasons now use Cricsheet structured JSON and remain `PRIMARY_OPEN_DATA_PARSED`, not independently official-scorecard verified.
- The 2026 community CSV is quarantined and must not be used for current player-performance analysis.
- Recompute field availability for both seasons from Cricsheet; never carry forward old community-source coverage assumptions.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are not included in the selected sources.
- Player aliases are merged only when explicitly listed in `data/mappings/player_aliases.csv`; remaining source labels stay separate.
