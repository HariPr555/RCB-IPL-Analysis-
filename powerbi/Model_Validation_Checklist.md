# Power BI model validation checklist

Use this after importing the latest `rcb-ipl-generated-data` artifact. This checklist is based on the actual generated CSV headers from successful GitHub Actions build #28 on 24 December 2026.

## 1. Import these tables

Required report tables:
- `DimDate.csv`
- `DimMatch_RCB.csv`
- `DimPlayer.csv`
- `DimTeam.csv`
- `FactDelivery_RCB.csv`
- `FactBattingInnings_RCB.csv`
- `FactBowlingInnings_RCB.csv`
- `FactTeamInnings_RCB.csv`
- `FactWicket_RCB.csv`
- `FactPartnership_RCB.csv`
- `DataQuality.csv`
- `ValidationChecks.csv`
- `FieldAvailability.csv`
- `PlayerAliasReview.csv`
- `ScorecardReconciliation.csv`
- `PlayerScorecardReconciliation.csv`
- `OfficialScorecardValidation.csv`
- `official_bowling_scorecard_validation.csv` (manual official bowling comparison ledger)

Do not import the separate `DimMatch_2025.csv` and `DimMatch_2026.csv` as additional active match dimensions if using the combined `DimMatch_RCB.csv`.

## 2. Set data types

- `season`, `innings`, `over_number`, `ball_in_over`, `delivery_number`, `date_key`, IDs and count columns: Whole Number where appropriate.
- `match_key`, `match_id`, player/team IDs, source labels, status fields and URLs: Text.
- `match_date`: Date.
- `non_boundary`, `non_boundary_available`, `is_rcb_batting`, `is_rcb_bowling`: Boolean.
- Runs, legal balls, wickets, overs and run rates: numeric types; do not import numeric measures as text.

## 3. Relationship rules

Create single-direction 1:* relationships from dimensions to facts. Do not create fact-to-fact relationships.

Core relationships:
- `DimMatch_RCB[match_key]` -> `FactDelivery_RCB[match_key]`
- `DimMatch_RCB[match_key]` -> each other match-grain fact table's `match_key`
- `DimDate[date_key]` -> `DimMatch_RCB[date_key]`
- `DimPlayer[player_id]` -> role-playing player dimensions, then to the corresponding player-role columns in facts.
- `DimTeam[team_id]` -> role-playing team dimensions, then to the corresponding team-role columns in facts.

For player roles, create Power Query references such as `DimBatter`, `DimBowler`, `DimNonStriker`, `DimDismissedPlayer`, `DimPartnershipBatter1`, and `DimPartnershipBatter2`. For team roles, create `DimBattingTeam` and `DimBowlingTeam`. This avoids multiple active relationships from one dimension causing ambiguous filter paths.

## 4. Validate keys before enabling relationships

For each dimension key, confirm:
- No blanks.
- No duplicates.
- One row per key.

For each fact foreign key, confirm:
- No unmatched values against its role-playing dimension.
- No unexpected blank values.
- Match keys are text and match exactly.

The latest build's automated checks report zero duplicate player, team and match dimension keys and zero missing delivery/player/team/match keys. Repeat these checks in Power BI after import.

## 5. Critical measure semantics

Use the supplied `powerbi/RCB_DAX_Measures.dax` as a starting point. Important rules:
- Batting balls faced exclude wides and include no-balls.
- Bowler legal balls exclude wides and no-balls.
- Bowler runs conceded exclude byes, leg-byes and penalty runs.
- Bowler wickets exclude run-outs and other non-bowler dismissals.
- Dot-ball percentage uses legal deliveries only.
- Boundary metrics must be filtered to rows where `non_boundary_available = TRUE` and `non_boundary = FALSE`.
- Use `winner` only when populated; denominator for win percentage must be matches with a known result.
- Preserve `source_name` and `data_status` in detail/QA views.

## 6. Data-confidence page

Show the following without combining their meanings:
- `PRIMARY_OPEN_DATA_PARSED`: parsed from Cricsheet structured JSON; not independently verified against every official scorecard.
- `PARTIAL_RECONCILIATION_MATCH`: only the explicitly compared fields have been checked.
- `SOURCE_LOCATED_NOT_RECONCILED` / pending: an official scorecard URL exists but comparison is not complete.
- Unavailable: no reliable value in the selected source; display blank or “Unavailable”, never zero.

Current dataset checkpoint:
- 20 CSV files in the artifact, including 18 official innings/batting validation rows and 5 official bowling validation rows.
- 7,217 delivery rows across 31 RCB matches: 2025 = 3,450 / 15 matches; 2026 = 3,767 / 16 matches.
- 43/43 automated validation checks passed.
- 165 source player labels remain unmapped and should remain separate pending review.
- Official scorecard reference register has 4 references for 2025 and 9 for 2026; three matches have partial reconciliation.
- 2025 Match 1: innings totals and five RCB batter run/ball rows match; remaining player rows are pending.
- 2025 Match 20: innings totals and five RCB bowling overs/runs-conceded/wickets match; batting player rows are pending.
- 2026 Final: innings totals and seven RCB batter run/ball rows match; GT batting rows and RCB bowling figures remain unchecked.
- Ball speed, wagon wheel, pitch maps and fielding coordinates are unavailable.

## 7. Release sign-off

- [ ] All tables imported and data types checked.
- [ ] Dimension keys unique and nonblank.
- [ ] No unmatched fact foreign keys.
- [ ] Relationships are 1:* and single direction.
- [ ] Role-playing dimensions prevent ambiguous paths.
- [ ] DAX measures manually checked against at least one scorecard per season.
- [ ] Data confidence labels visible on all pages.
- [ ] No unavailable field presented as zero.
- [ ] Official scorecard reconciliation status is explicit.
