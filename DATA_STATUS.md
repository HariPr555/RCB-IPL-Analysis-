# Data status conventions

| Status | Meaning |
|---|---|
| VERIFIED_OFFICIAL | Directly reported by an official IPL source and checked against the relevant match/scorecard. |
| SOURCE_REPORTED_SECONDARY | Published by a secondary statistics provider; reconcile before use. |
| PRIMARY_OPEN_DATA_PARSED | Parsed from Cricsheet structured match data; not automatically official-scorecard verified. |
| PARTIAL_RECONCILIATION_MATCH | Specific innings totals or player figures match an official scorecard; only the explicitly listed fields are verified, not the full match. |
| COMMUNITY_CSV_UNVERIFIED | Community-maintained dataset; internal consistency checks do not make it official. |
| AVAILABLE | Field is present for the stated record grain. |
| PARTIAL | Field is populated for only some records. |
| PARTIAL_EVENT_FIELD | Sparse event field, such as a fielder name that applies only to some dismissal types. |
| UNAVAILABLE | Field is absent from the available source; do not replace with zero. |
| NOT_DERIVABLE | Requires tracking/video or a richer data feed. |
| MANUAL_CONFIRMED | Source player label has an explicit, documented alias mapping in `data/mappings/player_aliases.csv`. |
| UNMAPPED_REVIEW | Source player label is retained as-is and has not been merged with another identity. |

## Important interpretation rules

- `ValidationChecks.csv` contains structural and internal reconciliation checks. PASS does not mean independent official scorecard verification.
- `FieldAvailability.csv` reports coverage with an explicit record grain (delivery, wicket event, match or source capability).
- A blank field is not evidence of a zero value.
- Boundary metrics require `non_boundary_available = TRUE` and `non_boundary = FALSE`. The active Cricsheet source provides non-boundary flags for both seasons; still retain the availability guard in DAX.
- Match result, toss and player-of-the-match coverage must be taken from the current Cricsheet-generated `FieldAvailability.csv`; do not carry forward assumptions from the quarantined 2026 community CSV.
- Every published visual should preserve season, source and verification context.

## Official scorecard reconciliation

- `data/verified/official_scorecard_reference_register.csv` is the match-level evidence register. `SOURCE_LOCATED_NOT_RECONCILED` means a URL was found but no comparison has been completed.
- `PARTIAL_RECONCILIATION_MATCH` means only the exact fields documented in the register and validation ledgers have been compared. It must never be presented as full-match verification.
- `data/verified/official_scorecard_validation.csv` stores innings totals and batter run/ball comparisons. `data/verified/official_bowling_scorecard_validation.csv` stores bowler overs, runs conceded and wickets.
- Only mark a match `VERIFIED_OFFICIAL` after both innings totals and all relevant batting and bowling scorecard figures have been reconciled, with discrepancies resolved or explicitly documented.
