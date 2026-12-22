# STATE (single source of truth for "where are we")

**Last updated:** 2026-12-22 by Claude
**Current milestone:** M1, real data through stages 01 to 03 (target 2026-11-24, overdue)

## Next action
| Owner | Task | Done when |
|---|---|---|
| **Rajin** | Get a static GTFS feed that covers 2026-11-23 to 2026-12-11 (Mobility Database archive mdb-3140, or the City). The FR04.3 lateness and the FR05.4 holdout now depend on matching the Fall logs to the Fall schedule. Also the wards and census DA downloads for stage 03 (`YOUR_CHECKLIST.md` Phase 5) | Feed and files in place; Claude starts stage 03 and checks the feed matches the logged trip ids |

Also open for Rajin, not blocking P2:
* Download wards and census DA data for stage 03 (`YOUR_CHECKLIST.md` Phase 5).
* Explain Hogg routes 2871 and 2870 in `stages/02_process/references/checkpoint_notes.md`
  (FR02.4), then review the stage 02 checkpoint.

## Stage states
Allowed values: `not started`, `contract only`, `coded (fixture)`, `ran on real data`, `reviewed by Rajin`, `done`.

| Stage | State | Requirements met | Notes |
|---|---|---|---|
| 01 acquire | ran on real data | FR01.1, FR01.2 | Feed fetched 2026-11-21 is expired (window 2026-01-04 to 2026-05-02). Vehicle and trip update URLs respond (polled live 2026-11-21) |
| 02 process | ran on real data | FR02.1, FR02.2, FR02.3 | FR02.4 fails only on Hogg routes 2871, 2870 (all trips invalid_duration, D10, speed blank); needs Rajin's note. Numbers describe the expired period |
| 03 spatial | coded (fixture) | FR03.1, FR03.2 on fixture | Population and streets not coded. Needs wards download |
| 04 realtime | logging ended | FR04.4 on live test (5 polls); FR04.2 (15 weekdays, PRD v1.2) | Loggers ran on `jinn-vps` 2026-11-21 to 2026-12-22, stopped and disabled by Rajin (D18). Logs (about 4.9 GB) stay on the server, read only. FR04.2: 15 weekdays in one period, Nov 23 to Dec 11 (D16, D18), not yet reviewed by Rajin. P2 done (D12 closed, `check_coverage.py`). Reliability script (FR04.3) not written; needs a static feed for the Fall period |
| 05 optimize | contract only | | Rules wait for advisor (Q1, Q2) |
| 06 impact | contract only | | Factors need sources |
| 07 map | contract only | | |
| 08 outreach | drafts ready | | Email not sent |

## Blockers
* Static GTFS feed is expired: 0 of 35 live trips matched it. Stage 04 delay and matching need a
  current feed (try the Mobility Database archive, mdb-3140, or the City).
* No static feed for Fall 2026: the logged trip ids cannot be matched to a schedule, which blocks FR04.3 and the FR05.4 holdout. No new realtime data can be collected (D18), so this feed must come from an archive or the City.
* Route level ridership not public.

## Outreach log
| Date | What | Result |
|---|---|---|
| | Email to Dr. Antonie | not sent |
| | Ridership request to City | not sent |
