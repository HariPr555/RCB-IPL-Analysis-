# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering match-level and ball-by-ball performance.

## Quick start

```bash
python -m pip install -r requirements.txt
python scripts/build_dataset.py
```

The pipeline downloads Cricsheet's IPL JSON archive for 2025 and the published community CSV for 2026, filters RCB matches, normalizes deliveries, and writes outputs to `data/generated/`.

## Current implementation

- `scripts/build_dataset.py`: ingestion and initial fact-table builder.
- `requirements.txt`: Python dependencies.
- `PROJECT_ROADMAP.md`: phased plan and remaining validation work.
- `data/templates/`: CSV schemas for planned model tables.
- `data/verified/`: source-attributed reference aggregates from earlier research; do not assume they reconcile to the newly generated ball-by-ball tables.
- `powerbi/RCB_DAX_Measures.dax`: starter measures; adjust names to match the generated schema.

Generated outputs:
- `FactDelivery_RCB.csv`
- `DimMatch_2025.csv`
- `FactBattingInnings_RCB.csv`
- `FactBowlingInnings_RCB.csv`
- `FactTeamInnings_RCB.csv`
- `FactWicket_RCB.csv`
- `DataQuality.csv`

## Data trust and limitations

- 2025 is parsed from Cricsheet structured JSON and should be reconciled against official scorecards before publication.
- 2026 is from a community-maintained CSV. The source README documents its schema, but this project labels it `COMMUNITY_CSV_UNVERIFIED` until match-by-match checks are complete.
- The current pipeline does not yet build partnerships or full player/team dimensions, and it does not handle every unusual dismissal or second-wicket edge case in the community file.
- Ball speed, wagon wheels, pitch maps and fielding coordinates are not present in these sources; they are not fabricated.
- Blank means unavailable, not zero. Retain `source_name` and `data_status` in analysis.

## Sources and attribution

1. Cricsheet downloads: https://cricsheet.org/downloads/
2. Cricsheet JSON format: https://cricsheet.org/format/json/
3. Cricsheet match data and licence: https://cricsheet.org/matches/
4. 2026 community dataset and schema: https://github.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/

Cricsheet's match data is published under the Open Data Commons attribution licence; retain attribution and follow the licence terms. Check the community repository's licence before redistributing its data.
