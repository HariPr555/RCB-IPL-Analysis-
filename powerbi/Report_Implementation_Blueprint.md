# RCB Power BI report implementation blueprint

## Data source
Use the generated CSV files from GitHub Actions artifact `rcb-ipl-generated-data` (latest successful run 51601985320). The artifact contains 20 CSV files. Do not mix files from different builds.

## Recommended report pages and visuals

### Page 1 — Executive scorecard
- KPI cards: RCB matches, wins, win rate (known results), aggregate team runs, wickets lost, innings run rate.
- Clustered column: season vs wins/losses (only where winner is known).
- Line/column: match-by-match RCB innings total and run rate.
- Slicers: season, opponent, venue.
- Data status banner: parsed source vs scorecard-reconciled status.

### Page 2 — Batting unit
- Player table: runs, balls, strike rate, fours, sixes.
- Bar chart: top run scorers.
- Scatter: strike rate vs runs, bubble size balls faced.
- Matrix: batter by season with runs and strike rate.
- Use FactBattingInnings for player innings aggregation. Explain that batting average needs dismissal-aware calculation; do not use innings count as dismissals.

### Page 3 — Bowling unit
- Player table: wickets, runs conceded, legal balls, economy, bowling average, bowling strike rate.
- Bar chart: wickets by bowler.
- Scatter: economy vs wickets.
- Use FactBowlingInnings. Ensure non-bowler dismissals are excluded by source calculation.

### Page 4 — Phase and delivery analysis
- Phase matrix: Powerplay / Middle / Death runs, legal balls, run rate and wickets.
- Over-by-over line chart: runs per over, split by season.
- Dot-ball percentage and confirmed boundary counts with boundary coverage.
- Use FactDelivery; exclude wides/no-balls from legal-ball denominator.

### Page 5 — Match centre
- Match list with date, opponent, venue, toss, winner and player of match.
- Drill-through to innings totals and player scorecards.
- Match selector filters delivery and player innings facts through match_key.

### Page 6 — Partnerships
- Highest partnerships, average stand runs, stand count.
- Player-pair table and season comparison.
- Show continuity_status and avoid implying all stands are equally complete if source status indicates otherwise.

### Page 7 — Data confidence
- Validation checks passed/failed.
- Player alias labels pending review.
- Field availability by season and record_grain.
- Scorecard reconciliation status by match and innings.
- Source name and data_status.
- Distinguish parsed structured data from independent official scorecard verification.

## Data model implementation
1. Load all CSVs from a single generated artifact.
2. Use DimMatch_RCB as the combined match dimension. Do not load DimMatch_2025 and DimMatch_2026 as active duplicate match dimensions.
3. Relate DimDate to DimMatch_RCB by date_key.
4. Use role-playing copies of DimPlayer and DimTeam in Power Query for each role. This prevents multiple active relationships and ambiguous filter paths.
5. Facts should connect to role-playing dimensions and DimMatch_RCB. Avoid fact-to-fact joins.
6. Hide technical IDs from report view after relationships are validated; retain source/status fields for QA.

## Important metric caveats
- Batting average = batter runs divided by dismissals, not innings count.
- Bowling average = runs conceded divided by bowler wickets.
- Bowling strike rate = legal balls divided by bowler wickets.
- Economy = runs conceded * 6 / legal balls.
- Dot balls use legal deliveries only.
- Boundary count must be filtered by non_boundary_available and non_boundary.
- Match win rate denominator includes only matches with known winner.
- Missing values are unavailable, never zero.
- 43/43 pipeline validation checks are internal checks, not official-scorecard reconciliation.
- Current checkpoint: 7,217 deliveries, 31 matches, 165 unmapped player labels; 18 official innings/batting validation rows and 5 official bowling validation rows are included. 2025 Match 1, 2025 Match 20 and the 2026 Final have partial official-scorecard reconciliation only.
