# Power BI build guide

## 1. Import and rename tables

Import the generated CSVs from the same `data/generated` folder. For a faster setup, paste `Power_Query_Import_Template.m` into a blank query named `RCB_Data`, change its `pDataFolder` value, then create reference queries using the expressions documented at the bottom of that file. Use the model names below:

| CSV | Model table |
|---|---|
| DimDate.csv | DimDate |
| DimMatch_RCB.csv | DimMatch_RCB |
| DimPlayer.csv | DimPlayer |
| DimTeam.csv | DimTeam |
| FactDelivery_RCB.csv | FactDelivery |
| FactBattingInnings_RCB.csv | FactBattingInnings |
| FactBowlingInnings_RCB.csv | FactBowlingInnings |
| FactTeamInnings_RCB.csv | FactTeamInnings |
| FactWicket_RCB.csv | FactWicket |
| FactPartnership_RCB.csv | FactPartnership |
| DataQuality.csv | DataQuality |
| ValidationChecks.csv | ValidationChecks |
| FieldAvailability.csv | FieldAvailability |
| PlayerAliasReview.csv | PlayerAliasReview |
| ScorecardReconciliation.csv | ScorecardReconciliation |
| PlayerScorecardReconciliation.csv | PlayerScorecardReconciliation |
| OfficialScorecardValidation.csv | OfficialScorecardValidation |
| OfficialBowlingScorecardValidation.csv | OfficialBowlingScorecardValidation |

## 2. Relationships

Use single-direction, one-to-many relationships from dimensions to facts. Do not connect fact tables directly.

| From | To | Cardinality / role |
|---|---|---|
| DimMatch_RCB[match_key] | Each fact[match_key] | 1:* |
| DimDate[date_key] | DimMatch_RCB[date_key] | 1:* |
| DimPlayer[player_id] | FactBattingInnings[player_id] | 1:* batter |
| DimPlayer[player_id] | FactBowlingInnings[player_id] | 1:* bowler |
| DimPlayer[player_id] | FactPartnership[batter_1_id] | 1:* batter 1 |
| DimPlayer[player_id] | FactPartnership[batter_2_id] | Role-playing copy for batter 2 |
| DimPlayer[player_id] | FactWicket[dismissed_player_id] | Role-playing copy for dismissed player |
| DimPlayer[player_id] | FactWicket[batter_id] | Role-playing copy for batter at wicket delivery |
| DimPlayer[player_id] | FactDelivery[non_striker_id] | Role-playing copy for non-striker |
| DimPlayer[player_id] | FactDelivery[batter_id] | Role-playing copy |
| DimPlayer[player_id] | FactDelivery[bowler_id] | Role-playing copy |
| DimTeam[team_id] | FactTeamInnings[batting_team_id] | 1:* batting team |
| DimTeam[team_id] | FactTeamInnings[bowling_team_id] | Role-playing copy |
| DimTeam[team_id] | FactBattingInnings[batting_team_id] | RCB batting team |
| DimTeam[team_id] | FactBattingInnings[bowling_team_id] | Role-playing copy for opposition |
| DimTeam[team_id] | FactBowlingInnings[batting_team_id] | Role-playing copy for opposition batting team |
| DimTeam[team_id] | FactBowlingInnings[bowling_team_id] | RCB bowling team |
| DimTeam[team_id] | FactWicket[batting_team_id] | Role-playing copy |
| DimTeam[team_id] | FactWicket[bowling_team_id] | Role-playing copy |
| DimTeam[team_id] | FactPartnership[batting_team_id] | RCB batting team |
| DimTeam[team_id] | FactPartnership[bowling_team_id] | Role-playing copy for opposition |
| DimTeam[team_id] | FactDelivery[batting_team_id] | Role-playing copy |
| DimTeam[team_id] | FactDelivery[bowling_team_id] | Role-playing copy |

For multiple player/team roles, duplicate the dimension in Power Query (for example, `DimBatter`, `DimBowler`, `DimBattingTeam`, `DimBowlingTeam`). Avoid ambiguous active paths. Set `date_key` to Whole Number in both date and match tables; `match_key` is Text.

## 3. Suggested report pages

1. **Executive overview** — season slicer, matches, win rate for known results, runs, wickets, run rate, source/verification status.
2. **Batting** — runs, average, strike rate, balls faced, fours/sixes where boundary data is available, player and innings comparison.
3. **Bowling** — wickets, economy, runs conceded, legal balls, bowler comparison.
4. **Phase analysis** — powerplay/middle/death run rate, wickets and dot-ball percentage.
5. **Match explorer** — match result, innings totals, venue, toss and player of the match where source data contains them.
6. **Partnerships** — stand runs, balls, wickets lost, highest stands and player pairs.
7. **Player impact** — contribution by player, batting/bowling role and season.
8. **Data quality & availability** — ValidationChecks, FieldAvailability, PlayerAliasReview, source status and missing-data explanations.

## 4. Metric definitions and caveats

- Batting balls faced exclude wides and include no-balls.
- Bowling legal balls exclude wides and no-balls.
- Bowler runs conceded exclude byes, leg-byes and penalty runs.
- Bowler wickets exclude run-outs and other non-bowler dismissals.
- Dot-ball percentage counts only legal deliveries: exclude both wides and no-balls from numerator and denominator.
- Boundary metrics must filter to `non_boundary_available = TRUE` and `non_boundary = FALSE`. Recalculate this coverage for both seasons from Cricsheet's JSON fields; do not carry forward the old community-source coverage assumptions. Cricsheet's `actual_delivery` label is retained separately from the unique delivery row sequence.
- Match win percentage must use only matches with a known winner. Both seasons now use Cricsheet match metadata; still display only results that are populated in the source.
- Use `FieldAvailability` to explain unavailable fields; check its `record_grain` before interpreting coverage percentages. Never interpret missing as zero.
- Keep source and data status visible; both seasons currently use Cricsheet, while the old 2026 community file is quarantined. The current generated validation file contains nine MATCH rows, all scoped to the 2026 Final: two innings-total comparisons and seven RCB batter runs/balls comparisons. This is partial reconciliation, not verification of nine separate matches. GT batter rows and RCB bowling figures remain unchecked; see the official reference register for the full source status.

## 5. Official scorecard reconciliation workflow

The generated `ScorecardReconciliation` and `PlayerScorecardReconciliation` tables contain source figures and blank official-scorecard fields. Populate official figures and source URLs only after checking the corresponding official scorecard; change `review_status` from `PENDING_OFFICIAL_SCORECARD` only after the comparison is complete. Do not overwrite source figures. Keep batter and innings-total comparisons in `OfficialScorecardValidation`; bowling figures are not currently independently reconciled in a dedicated validation table. Do not infer bowling verification from the batting/innings validation rows.

## 6. Validation before publication

The pipeline checks structural integrity, innings totals, partnership-run totals, player aggregate-to-delivery reconciliation, and wicket-event row counts for both Cricsheet seasons. These are automated internal checks; they do not replace independent official scorecard verification.
