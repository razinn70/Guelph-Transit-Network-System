# STATE (single source of truth for "where are we")

**Last updated:** 2026-11-21 by Claude
**Current milestone:** M1, real data through stages 01 to 03 (target 2026-11-24)

## Next action
| Owner | Task | Done when |
|---|---|---|
| **Claude** | P2: fix the two D12 recovery issues in `log_trip_updates.py` (keys must reload successfully before any write; summary state adopted only after its file is saved), with tests. Then stage 03 wards | P2 diff review passes, tests pass, committed |

After P2: Rajin downloads wards (`YOUR_CHECKLIST.md` Phase 5) and runs stage 03.

Also open for Rajin, not blocking P2:
* Long loggers now run on `jinn-vps` (D14, started 2026-11-21 21:07). Stop the laptop
  loggers, and log the server start date in `stages/04_realtime/references/logging_notes.md`
  (M2, FR04.2). Check, download and redeploy commands: `stages/04_realtime/CONTEXT.md`, Server.
* Explain Hogg routes 2871 and 2870 in `stages/02_process/references/checkpoint_notes.md`
  (FR02.4), then review the stage 02 checkpoint.
* Get a current static GTFS feed (see Blockers).

## Stage states
Allowed values: `not started`, `contract only`, `coded (fixture)`, `ran on real data`, `reviewed by Rajin`, `done`.

| Stage | State | Requirements met | Notes |
|---|---|---|---|
| 01 acquire | ran on real data | FR01.1, FR01.2 | Feed fetched 2026-11-21 is expired (window 2026-01-04 to 2026-05-02). Vehicle and trip update URLs respond (polled live 2026-11-21) |
| 02 process | ran on real data | FR02.1, FR02.2, FR02.3 | FR02.4 fails only on Hogg routes 2871, 2870 (all trips invalid_duration, D10, speed blank); needs Rajin's note. Numbers describe the expired period |
| 03 spatial | coded (fixture) | FR03.1, FR03.2 on fixture | Population and streets not coded. Needs wards download |
| 04 realtime | coded, tested live | FR04.4 on live test (5 polls) | Trip update logger added (D9, D11); D12 known limits, fix is P2. Long loggers running on `jinn-vps` since 2026-11-21 (D14). P2 needs a redeploy. Reliability script not written; delay waits for a matching static feed |
| 05 optimize | contract only | | Rules wait for advisor (Q1, Q2) |
| 06 impact | contract only | | Factors need sources |
| 07 map | contract only | | |
| 08 outreach | drafts ready | | Email not sent |

## Blockers
* Static GTFS feed is expired: 0 of 35 live trips matched it. Stage 04 delay and matching need a
  current feed (try the Mobility Database archive, mdb-3140, or the City).
* Route level ridership not public.

## Outreach log
| Date | What | Result |
|---|---|---|
| | Email to Dr. Antonie | not sent |
| | Ridership request to City | not sent |
