# STATE (single source of truth for "where are we")

**Last updated:** 2026-12-22 by Claude
**Current milestone:** M1, real data through stages 01 to 03 (target 2026-11-24, overdue)

## Next action
| Owner | Task | Done when |
|---|---|---|
| **Claude** | P2: fix the two D12 recovery issues in `log_trip_updates.py` (keys must reload successfully before any write; summary state adopted only after its file is saved), and add the read only coverage checker `check_coverage.py` (FR04.2, D16). PLAN P2 is in `logs/agent_channel.md` with Codex's review | Rajin approves PLAN P2, diff review passes, tests pass, committed, and redeployed to `jinn-vps` before Winter service starts |

Also open for Rajin, not blocking P2:
* FR04.2 is not met in Fall (D16): 15 weekdays in one period, Nov 23 to Dec 11. Winter is the
  FR04.2 period. If Winter weekday service starts 2027-01-04, 20 weekdays end 2027-01-29, so M5
  (2027-01-31) holds only with no period break. Decide whether M5 moves (needs DECISIONS.md and
  a PRD version bump).
* Download wards and census DA data for stage 03 (`YOUR_CHECKLIST.md` Phase 5).
* Explain Hogg routes 2871 and 2870 in `stages/02_process/references/checkpoint_notes.md`
  (FR02.4), then review the stage 02 checkpoint.
* Get a current static GTFS feed, ideally the Winter one (see Blockers).
* Approve or refuse the P2 redeploy (it restarts both loggers).

## Stage states
Allowed values: `not started`, `contract only`, `coded (fixture)`, `ran on real data`, `reviewed by Rajin`, `done`.

| Stage | State | Requirements met | Notes |
|---|---|---|---|
| 01 acquire | ran on real data | FR01.1, FR01.2 | Feed fetched 2026-11-21 is expired (window 2026-01-04 to 2026-05-02). Vehicle and trip update URLs respond (polled live 2026-11-21) |
| 02 process | ran on real data | FR02.1, FR02.2, FR02.3 | FR02.4 fails only on Hogg routes 2871, 2870 (all trips invalid_duration, D10, speed blank); needs Rajin's note. Numbers describe the expired period |
| 03 spatial | coded (fixture) | FR03.1, FR03.2 on fixture | Population and streets not coded. Needs wards download |
| 04 realtime | coded, tested live | FR04.4 on live test (5 polls) | Long loggers on `jinn-vps` since 2026-11-21 (D14). Logging every day since; weekdays Nov 23 to Dec 18 checked 2026-12-22 (`logging_notes.md`). FR04.2 not met in Fall: 15 weekdays in one period (D16). Winter is the FR04.2 period. D12 fix is P2 (needs a redeploy). Reliability script not written; delay waits for a matching static feed |
| 05 optimize | contract only | | Rules wait for advisor (Q1, Q2) |
| 06 impact | contract only | | Factors need sources |
| 07 map | contract only | | |
| 08 outreach | drafts ready | | Email not sent |

## Blockers
* Static GTFS feed is expired: 0 of 35 live trips matched it. Stage 04 delay and matching need a
  current feed (try the Mobility Database archive, mdb-3140, or the City).
* FR04.3 needs one full service period. Winter needs its own static feed for matching.
* Route level ridership not public.

## Outreach log
| Date | What | Result |
|---|---|---|
| | Email to Dr. Antonie | not sent |
| | Ridership request to City | not sent |
