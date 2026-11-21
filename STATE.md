# STATE (single source of truth for "where are we")

**Last updated:** 2026-11-17 by Claude
**Current milestone:** M1, real data through stages 01 to 03 (target 2026-11-24)

## Next action
| Owner | Task | Done when |
|---|---|---|
| **Rajin** | `YOUR_CHECKLIST.md` Phases 0 to 3: set up, push to GitHub, fetch real data, start logger | 4 tests PASS, 3 realtime feeds OK, logger running |

## Stage states
Allowed values: `not started`, `contract only`, `coded (fixture)`, `ran on real data`, `reviewed by Rajin`, `done`.

| Stage | State | Requirements met | Notes |
|---|---|---|---|
| 01 acquire | coded (fixture) | | Never run on real Guelph data |
| 02 process | coded (fixture) | FR02.3 | |
| 03 spatial | coded (fixture) | FR03.1, FR03.2 on fixture | Population and streets not coded |
| 04 realtime | coded (fixture) | | Reliability script not written |
| 05 optimize | contract only | | Rules wait for advisor (Q1, Q2) |
| 06 impact | contract only | | Factors need sources |
| 07 map | contract only | | |
| 08 outreach | drafts ready | | Email not sent |

## Blockers
* Realtime vehicle and trip URLs unverified (FR01.3).
* Route level ridership not public.

## Outreach log
| Date | What | Result |
|---|---|---|
| | Email to Dr. Antonie | not sent |
| | Ridership request to City | not sent |
