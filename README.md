# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads Cricsheet IPL JSON for 2025 and a community-maintained CSV for 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`. GitHub Actions also builds the tables and publishes a workflow artifact.

## Generated tables

- `FactDelivery_RCB.csv` — delivery-level batting, bowling, extras, wicket and phase fields.
- `FactBattingInnings_RCB.csv` — RCB batter aggregates by innings.
- `FactBowlingInnings_RCB.csv` — RCB bowling aggregates by innings.
- `FactTeamInnings_RCB.csv` — innings totals, wickets, legal balls and run rate for both sides in RCB matches.
- `FactWicket_RCB.csv` — dismissal event rows.
- `FactPartnership_RCB.csv` — derived RCB batting stands; continuity and innings-run reconciliation checks are emitted.
- `DimPlayer.csv` — observed player source labels and roles.
- `DimTeam.csv` — observed team names.
- `DimMatch_2025.csv` and `DimMatch_2026_community.csv` — season-specific match metadata.
- `DataQuality.csv` and `ValidationChecks.csv` — source status and automated checks.

## Latest build snapshot

The latest successful artifact (workflow run 51593856784) contains 7,208 delivery rows: 3,450 for 2025 across 15 matches and 3,758 for 2026 across 16 matches. The generated partnership table has 191 stands across 31 RCB batting innings. In the inspected artifact, all 31 partnership-run totals matched their corresponding RCB innings totals and all 191 stands had continuity status `OK`.

These are internal consistency checks, not independent official scorecard verification.

## Data trust and limitations

- 2025 is `PRIMARY_OPEN_DATA_PARSED` from Cricsheet structured JSON; reconcile against official scorecards before publication.
- 2026 is `COMMUNITY_CSV_UNVERIFIED`. The source cumulative score fields matched the project's derived runs and wickets for 32 of 32 innings in the inspected build, but this is internal reconciliation against the same community file, not official verification.
- Player IDs are currently generated from sorted source labels and are build-local; they are not yet alias-resolved or guaranteed stable when new names appear.
- Partnership runs reconcile to RCB innings totals in the inspected artifact; review the algorithm and official scorecards before treating individual stands as official scorecard values.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are absent from these sources and are not fabricated.
- Blank means unavailable, not zero. Preserve `source_name` and `data_status` in reports.

## Power BI model

Import the generated CSVs. Recommended relationships:
- `DimPlayer[player_name]` 1:* to the corresponding player-name columns in batting, bowling, delivery and partnership facts (use role-specific player dimensions or duplicate dimensions if multiple roles need independent slicers).
- `DimTeam[team_name]` 1:* to batting_team and bowling_team where required (prefer role-playing copies for separate team slicers).
- Match dimensions should be unified into one `DimMatch` only after normalizing match IDs and metadata across seasons.
- Keep `FactDelivery_RCB` at delivery grain; do not join it directly to other fact tables in a way that multiplies rows.

Use `powerbi/RCB_DAX_Measures.dax` as a starting point. Check column names after import.

## Sources and attribution

1. Cricsheet downloads: https://cricsheet.org/downloads/
2. Cricsheet JSON format: https://cricsheet.org/format/json/
3. Cricsheet match data and licence: https://cricsheet.org/matches/
4. 2026 community dataset: https://github.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/

Cricsheet data requires attribution under its published licence. Check the community repository's licence before redistributing its data.
