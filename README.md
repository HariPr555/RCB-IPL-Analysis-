# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads the Cricsheet IPL JSON archive for both 2025 and 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`. The previously used 2026 community CSV is quarantined after an official-final player-scorecard mismatch and is no longer ingested. Cricsheet downloads are checked for valid ZIP bytes and retried with browser-like request headers; an anti-bot response fails with a diagnostic rather than being parsed as ZIP data.

## Latest successful build

The most recent validated artifact will be linked here after the Cricsheet-only rebuild succeeds. Earlier builds used the now-quarantined 2026 community CSV and must not be used for final player-performance analysis.

- Delivery and match counts for both seasons are regenerated from Cricsheet and will be reported from the latest successful artifact.
- 221 batting innings player records, 178 bowling innings player records, 62 team innings, 367 wicket events and 191 RCB partnership stands.
- 193 canonical player dimension rows from 200 distinct source labels; 17 explicit alias mappings and 183 labels retained for review.
- 10 team dimension rows, 31 match rows and 31 date rows.
- 45 automated validation rows, all PASS. These include batting/bowling aggregate reconciliation, partnership totals, wicket-event counts, foreign-key completeness and dimension-key uniqueness.
- Partnership totals and player aggregates are rebuilt from Cricsheet for both seasons, then checked by the validation suite.
- Community-source cumulative-score checks are retired; Cricsheet is now the single primary source for both seasons.
- Official scorecard review templates contain 62 innings rows and 399 player batting/bowling rows, all marked `PENDING_OFFICIAL_SCORECARD`.

## Official scorecard reference tracking

`data/verified/official_scorecard_reference_register.csv` records official IPLT20 match-centre pages located so far (4 references for 2025 and 9 for 2026). Every row is deliberately marked `SOURCE_LOCATED_NOT_RECONCILED`: locating an official page is not the same as comparing its innings and player figures with the project facts. The register is a partial source-discovery log, not a claim that all 31 RCB matches have been verified.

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

Cricsheet data requires attribution under its published licence. See `source_manifest.csv` for ingestion, quarantine and verification status of all listed sources.
