# Data status conventions

| Status | Meaning |
|---|---|
| VERIFIED_OFFICIAL | Directly reported by an official IPL source. |
| SOURCE_REPORTED_SECONDARY | Published by a secondary statistics provider; reconcile before use. |
| PRIMARY_OPEN_DATA_PARSED | Parsed from Cricsheet structured match data. |
| COMMUNITY_CSV_UNVERIFIED | Community dataset; reconcile to scorecards. |
| UNAVAILABLE | Field is absent from the available source; do not replace with zero. |
| NOT_DERIVABLE | Requires tracking/video or a richer scorecard feed. |

Every published visual should preserve season, source, and verification context. A blank cell is not evidence of a zero value.
