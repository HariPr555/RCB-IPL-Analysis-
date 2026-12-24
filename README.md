# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads Cricsheet IPL JSON for 2025 and a community-maintained CSV for 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`. Cricsheet downloads are checked for valid ZIP bytes and retried with browser-like request headers; if an anti-bot page is returned, the build fails with a diagnostic rather than trying to parse HTML as ZIP data.

## Generated tables

- `FactDelivery_RCB.csv` — delivery grain, actual-delivery label, player/team IDs, phase, RCB batting/bowling flags and source status.
- `FactBattingInnings_RCB.csv` — RCB batter aggregates by innings, including stable player IDs.
- `FactBowlingInnings_RCB.csv` — RCB bowling aggregates by innings, including stable player IDs.
- `FactTeamInnings_RCB.csv` — innings totals, wickets, legal balls and run rate for both sides in RCB matches.
- `FactWicket_RCB.csv` — one row per dismissal event, including multiple dismissals on one delivery.
- `FactPartnership_RCB.csv` — derived RCB batting stands, player IDs, continuity and innings-run reconciliation.
- `DimPlayer.csv` — canonical player names, deterministic IDs, source labels and observed roles.
- `PlayerAliasReview.csv` — explicit mapped aliases and all source labels still requiring review.
- `ScorecardReconciliation.csv` and `PlayerScorecardReconciliation.csv` — source figures prefilled for independent official-scorecard review.
- `DimDate.csv` — shared calendar dimension.
- `DimMatch_RCB.csv` — conformed season-qualified match dimension.
- `DimTeam.csv` — team names and deterministic IDs.
- `DimMatch_RCB.csv` — conformed match dimension with season-qualified match key and date key.
- `DimDate.csv` — calendar dimension.
- `DataQuality.csv`, `ValidationChecks.csv` and `FieldAvailability.csv` — source status, automated checks and field-level coverage (coverage denominators are labelled by record grain).

Player alias overrides are maintained in `data/mappings/player_aliases.csv`. Only explicit entries are merged. Other labels remain separate and appear as `UNMAPPED_REVIEW`; do not merge names based only on initials or similarity. Player and team IDs are deterministic hashes of canonical labels, so they remain stable as new names are added.

## Power BI model

Recommended one-to-many relationships:
- `DimMatch_RCB[match_key]` → each fact table's `match_key`.
- `DimDate[date_key]` → `DimMatch_RCB[date_key]`.
- `DimPlayer[player_id]` → batting, bowling, and partnership player ID columns. Use role-playing copies of DimPlayer for simultaneous batter/bowler slicers on FactDelivery.
- `DimTeam[team_id]` → batting and bowling team ID columns. Use role-playing copies for separate team slicers.

Keep `FactDelivery_RCB` at delivery grain; do not directly join fact tables to one another because that can multiply rows. Preserve `source_name` and `data_status` in report-level QA views.

## Data trust and limitations

- 2025 is `PRIMARY_OPEN_DATA_PARSED` from Cricsheet structured JSON; reconcile against official scorecards before publication.
- 2026 is `COMMUNITY_CSV_UNVERIFIED`. Its source cumulative score fields matched project-derived runs and wickets in the prior inspected artifact, but that is internal reconciliation against the same community file, not independent official verification.
- Partnership runs matched RCB innings totals and continuity checks passed in the prior inspected artifact. Re-run these checks after every pipeline change; individual stands still need independent scorecard validation.
- Batting balls faced exclude wides and include no-balls. Bowler runs exclude byes, leg-byes and penalty runs. Bowler wickets exclude run-outs and other non-bowler dismissals.
- The Cricsheet source provides an `actual_delivery` label and a `non_boundary` flag; the 2026 community CSV currently lacks the non-boundary flag, so 2026 boundary metrics are explicitly unavailable. Ball speed, wagon wheels, pitch maps and fielding coordinates are absent from the current sources and are not fabricated.
- Blank means unavailable, not zero. Do not treat a missing field as a zero.

## Sources and attribution

1. Cricsheet downloads: https://cricsheet.org/downloads/
2. Cricsheet JSON format: https://cricsheet.org/format/json/
3. Cricsheet match data and licence: https://cricsheet.org/matches/
4. 2026 community dataset: https://github.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/

Cricsheet data requires attribution under its published licence. Check the community repository's licence before redistributing its data.
