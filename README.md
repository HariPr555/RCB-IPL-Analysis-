# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads the Cricsheet IPL JSON archive for both 2025 and 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`. The previously used 2026 community CSV is quarantined after an official-final player-scorecard mismatch and is no longer ingested. Cricsheet downloads are checked for valid ZIP bytes and retried with browser-like request headers; an anti-bot response fails with a diagnostic rather than being parsed as ZIP data.

## Latest successful build

The current Cricsheet-only rebuild (20 CSV files) is successful on [GitHub Actions run 51601985320](https://github.com/HariPr555/RCB-IPL-Analysis-/actions/runs/51598528463). The artifact SHA-256 is `d92b32c2084077ac273755cac5e14d9aa049dfcc3e51dc25476d3ab58867b013`. It replaces the previous 2026 community CSV ingestion with Cricsheet JSON for both seasons.

- 7,217 delivery rows across 31 RCB matches: 3,450 deliveries / 15 matches in 2025 and 3,767 deliveries / 16 matches in 2026.
- 221 batting-innings player rows, 178 bowling-innings player rows, 62 team innings, 367 wicket events and 191 RCB partnership stands.
- 185 canonical player dimension rows from 185 source labels; 20 explicit aliases are mapped and 165 labels remain in review.
- 31 match rows and 31 date rows.
- 43 automated validation checks: all 43 PASS. The obsolete community-CSV cumulative-score checks have been removed because Cricsheet does not supply that field.
- Both seasons have 100% availability for actual delivery labels and non-boundary flags; match-winner metadata is available for all 15 2025 and 16 2026 matches. Fielder names are partial (76.70% in 2025; 78.53% in 2026).
- Ball speed, wagon wheel, pitch maps and fielding coordinates remain unavailable.

## Official scorecard reference tracking

`data/verified/official_scorecard_reference_register.csv` records official IPLT20 match-centre pages located so far (4 references for 2025 and 9 for 2026). Most rows remain `SOURCE_LOCATED_NOT_RECONCILED`. Three matches have partial reconciliation: (1) 2025 Match 1 (KKR vs RCB): both innings totals and all five RCB batting player run/ball figures match; RCB bowling figures and KKR batting player rows remain pending. (2) 2025 Match 20 (MI vs RCB): both innings totals and all five RCB bowling overs/runs-conceded/wickets match; both teams' batting player rows remain pending. (3) 2026 Final: both innings totals and all seven RCB batting player run/ball figures match; GT batting player rows and RCB bowling figures remain pending. None is marked as fully verified. RCB bowling comparisons are stored separately in `data/verified/official_bowling_scorecard_validation.csv`.

## Generated tables

- `FactDelivery_RCB.csv` — delivery grain, actual-delivery label, player/team IDs, phase, RCB batting/bowling flags and source status.
- `FactBattingInnings_RCB.csv` / `FactBowlingInnings_RCB.csv` — player aggregates by innings with player and team keys.
- `FactTeamInnings_RCB.csv` — innings totals, wickets, legal balls and run rate.
- `FactWicket_RCB.csv` — one row per dismissal event, including multiple dismissals on one delivery.
- `FactPartnership_RCB.csv` — derived RCB batting stands, player IDs, continuity and innings-run reconciliation.
- `DimPlayer.csv`, `DimTeam.csv`, `DimMatch_RCB.csv`, `DimDate.csv` — conformed dimensions with deterministic IDs and season-qualified match keys.
- `PlayerAliasReview.csv` — explicit mapped aliases and source labels still requiring review.
- `ScorecardReconciliation.csv` / `PlayerScorecardReconciliation.csv` — prefilled source figures and blank official-scorecard fields for manual validation.
- `DataQuality.csv`, `ValidationChecks.csv`, `FieldAvailability.csv` — provenance, internal checks and field-level coverage with explicit record grain.
- `OfficialScorecardValidation.csv` (18 rows) and `OfficialBowlingScorecardValidation.csv` (5 rows) — manually reconciled official scorecard evidence for the explicitly compared fields.

Player alias overrides are maintained in `data/mappings/player_aliases.csv`. Only explicit entries are merged. Other labels remain separate and appear as `UNMAPPED_REVIEW`; do not merge names based only on initials or similarity. Player and team IDs are deterministic hashes of canonical labels.


**Critical 2026 validation finding:** the old community CSV failed the official IPLT20 Final comparison: Virat Kohli was 75 off 42 in the official scorecard versus 6 off 9 in that CSV, and the source-derived innings length was 17.2 overs versus the official 18.0. The source is now quarantined and excluded from the current pipeline. Row-level historical differences remain in `data/verified/official_scorecard_discrepancies.csv`. The replacement Cricsheet 2026 data must still be reconciled against the official scorecard before it is called verified.

## Power BI

Import the generated CSVs and follow `powerbi/PowerBI_Model_Guide.md` for star-schema relationships, role-playing dimensions, report pages and validation. Use `powerbi/RCB_DAX_Measures.dax` for starter measures. Do not connect fact tables directly; connect facts through dimensions.

## Data trust and limitations

- Both 2025 and 2026 are `PRIMARY_OPEN_DATA_PARSED` from Cricsheet structured JSON; neither season is independently official-scorecard verified until scorecard reconciliation is completed.
- Field availability, match results, toss details and fielder names are now derived from the same Cricsheet archive for both seasons; consult the regenerated `FieldAvailability.csv` for actual coverage.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are absent from the selected sources and are not fabricated.
- Batting balls faced exclude wides and include no-balls. Bowler runs exclude byes, leg-byes and penalty runs. Bowler wickets exclude run-outs and other non-bowler dismissals.
- Blank means unavailable, not zero. Preserve `source_name` and `data_status` in every report.

## Sources and attribution

1. Cricsheet downloads: https://cricsheet.org/downloads/
2. Cricsheet JSON format: https://cricsheet.org/format/json/
3. Cricsheet match data and licence: https://cricsheet.org/matches/

Cricsheet match data is licensed under the Open Data Commons Attribution License (ODC-BY 1.0); credit Cricsheet when redistributing derived data. See `source_manifest.csv` for ingestion, quarantine and verification status of all listed sources.
