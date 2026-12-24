# Data status conventions

| Status | Meaning |
|---|---|
| VERIFIED_OFFICIAL | Directly reported by an official IPL source and checked against the relevant match/scorecard. |
| SOURCE_REPORTED_SECONDARY | Published by a secondary statistics provider; reconcile before use. |
| PRIMARY_OPEN_DATA_PARSED | Parsed from Cricsheet structured match data; not automatically official-scorecard verified. |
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
- Boundary metrics require `non_boundary_available = TRUE` and `non_boundary = FALSE`. The 2026 community source currently does not provide the non-boundary flag, so boundary metrics must exclude 2026 until a source with that field is obtained.
- 2026 match winner/toss/player-of-match metadata is not present in the current community CSV pipeline; win percentage should use known results only.
- Every published visual should preserve season, source and verification context.
