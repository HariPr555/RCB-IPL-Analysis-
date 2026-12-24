# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads Cricsheet IPL JSON for 2025 and a community-maintained CSV for 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`. Cricsheet downloads are checked for valid ZIP bytes and retried with browser-like request headers; an anti-bot response fails with a diagnostic rather than being parsed as ZIP data.

## Latest successful build

GitHub Actions run [51596250234](https://github.com/HariPr555/RCB-IPL-Analysis-/actions/runs/51596250234) completed successfully after adding longer Cricsheet download retries and serialized build settings. The generated artifact contains:

- 7,208 delivery rows across 31 RCB matches: 3,450 deliveries / 15 matches in 2025 and 3,758 deliveries / 16 matches in 2026.
- 221 batting innings player records, 178 bowling innings player records, 62 team innings, 367 wicket events and 191 RCB partnership stands.
- 193 canonical player dimension rows from 200 distinct source labels; 17 explicit alias mappings and 183 labels retained for review.
- 10 team dimension rows, 31 match rows and 31 date rows.
- 45 automated validation rows, all PASS. These include batting/bowling aggregate reconciliation, partnership totals, wicket-event counts, foreign-key completeness and dimension-key uniqueness.
- Partnership runs match all 31 RCB batting innings (15/15 in 2025 and 16/16 in 2026); no partnership continuity warnings.
- 2026 source cumulative scores reconcile for 32/32 innings. This is internal consistency against the same community file, not independent official scorecard verification.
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


**Critical 2026 validation finding:** the official IPLT20 final scorecard (31 May 2026) confirms GT 155/8 and RCB 161/5, matching the community file's innings totals, but the RCB batting player figures do not match: for example, official Virat Kohli 75 off 42 versus community-source 6 off 9; official innings length 18.0 overs versus source-derived 17.2. This proves team-total reconciliation alone is insufficient. The final is marked `RECONCILIATION_FAILED` in the reference register, with row-level differences in `data/verified/official_scorecard_discrepancies.csv`. Treat 2026 player batting aggregates and over-based rates as untrusted until the source is corrected or independently rebuilt.

## Power BI

Import the generated CSVs and follow `powerbi/PowerBI_Model_Guide.md` for star-schema relationships, role-playing dimensions, report pages and validation. Use `powerbi/RCB_DAX_Measures.dax` for starter measures. Do not connect fact tables directly; connect facts through dimensions.

## Data trust and limitations

- 2025 is `PRIMARY_OPEN_DATA_PARSED` from Cricsheet structured JSON; it is not yet independently official-scorecard verified.
- 2026 is `COMMUNITY_CSV_UNVERIFIED`. Internal cumulative-score and player-aggregate checks pass, but independent official scorecard verification remains outstanding.
- The latest availability register shows 2025 non-boundary flags for 100% of delivery rows; the 2026 community source has 0% coverage for this field. Boundary metrics exclude records where the flag is unavailable.
- The 2025 source has match winner metadata for all 15 RCB matches and fielder names for 135 of 176 wicket events. The 2026 source currently has no match winner or fielder-name fields.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are absent from the selected sources and are not fabricated.
- Batting balls faced exclude wides and include no-balls. Bowler runs exclude byes, leg-byes and penalty runs. Bowler wickets exclude run-outs and other non-bowler dismissals.
- Blank means unavailable, not zero. Preserve `source_name` and `data_status` in every report.

## Sources and attribution

1. Cricsheet downloads: https://cricsheet.org/downloads/
2. Cricsheet JSON format: https://cricsheet.org/format/json/
3. Cricsheet match data and licence: https://cricsheet.org/matches/
4. 2026 community dataset: https://github.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/

Cricsheet data requires attribution under its published licence. Check the community repository's licence before redistributing its data. See `source_manifest.csv` for ingestion and verification status of all listed sources.
