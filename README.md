# RCB IPL Analysis | 2025–2026

A Power BI analytics project for Royal Challengers Bengaluru (RCB), covering season-level comparisons and a ball-by-ball data model.

## Repository status
This repository contains a starter analytics kit: source register, data-status rules, selected source-attributed season aggregates, CSV schemas, and starter DAX measures. It is **not yet a complete, independently validated ball-by-ball dataset**.

## Folder structure
- `data/verified/`: selected source-attributed season aggregates. Secondary-source figures are labelled and should be reconciled.
- `data/templates/`: CSV schemas for the intended Power BI star schema.
- `powerbi/`: starter DAX measures.
- `source_manifest.csv`: source URLs and verification notes.
- `DATA_STATUS.md`: status definitions and interpretation rules.

## Recommended Power BI model
Load the CSVs and build relationships around Season, Match, Team, and Player dimensions. Intended facts include deliveries, batting innings, bowling innings, team innings, partnerships, and wickets. Use a composite match key such as `season & "-" & match_id` where source IDs may overlap.

## Data integrity
- Blank values mean unavailable/not supplied, not zero.
- Do not combine official, secondary, parsed-open-data, and community data without retaining a source/status field.
- Reconcile match totals, innings totals, wickets, extras, and player aggregates against scorecards before publishing.
- Tracking metrics such as ball speed, wagon wheels, pitch maps, and fielding coordinates are unavailable in the listed sources; do not fabricate them.

## Sources
1. Cricsheet IPL downloads: https://cricsheet.org/downloads/ipl_json.zip
2. Cricsheet licensing and data: https://cricsheet.org/
3. IPL 2026 community dataset: https://github.com/heisenricher/IPL-2026-BALL-BY-BALL-DATA-/
4. openIPL schema reference: https://github.com/sachin-dul/openIPL
5. Official IPL player statistics: https://www.iplt20.com/players/3c2267a5-45fa-4fac-8a29-9b78947f5f6c/virat-kohli/stats
6. Cricbuzz RCB statistics: https://www.cricbuzz.com/cricket-team/royal-challengers-bengaluru/59/stats
7. AdvanceCricket RCB 2025 records: https://advancecricket.com/team/royal-challengers-bengaluru-ipl-2025/11140

Cricsheet data is distributed under ODC-By; retain attribution and follow the applicable license. Check the community dataset's license before redistribution.
