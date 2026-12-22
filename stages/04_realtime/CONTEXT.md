# Stage 04: Realtime (Layer 2 contract)

**Requirements:** FR04.1 to FR04.4 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Record what buses actually do, so the analysis is not based on the timetable alone.

## Inputs
| Input | Where |
|---|---|
| Vehicle positions feed (`rt_vehicles`) | URL in `_config/data_sources.md` |
| Trip updates feed (`rt_trips`) | URL in `_config/data_sources.md` |
| Static GTFS (for matching trips) | `stages/01_acquire/output/gtfs_latest.zip` |

## Process
1. **Start now:** `python stages/04_realtime/scripts/log_vehicles.py`
   Polls every 30 s, writes `output/logs/vehicles_YYYYMMDD.csv`. Skips duplicate snapshots.
   Aim for at least 4 weeks of weekday data inside one service period.
2. **Start now, as a second process:** `python stages/04_realtime/scripts/log_trip_updates.py`
   (FR04.4, D9). Polls every 30 s, writes `output/logs/trip_updates_YYYYMMDD.csv`.
   For each trip with a vehicle assigned it keeps at most 2 stops, chosen by time against the
   feed header timestamp: `last_passed` (latest event time at or before it) and `next` (earliest
   event time after it). Event time is arrival time, or departure time when arrival is missing.
   SKIPPED and NO_DATA stops, stops with no time, and stops with no `stop_sequence` are skipped.
   No duplicate (`trip_id`, `stop_sequence`, `feed_timestamp`) rows, including across restarts:
   on start the file is cut back to its last complete line and its keys are reloaded.
   If a write fails and the keys cannot be reloaded either, nothing more is written until a
   reload succeeds; the daily summary changes in memory only after its file is saved (D12, P2).
   **Modified trips (D11).** Guelph publishes detours as GTFS Realtime modified trips, often
   alongside the plain entity for the same trip. Trip id is `trip_properties.trip_id`, then
   `trip_id`, then `modified_trip.affected_trip_id` (`trip_id_source` says which). When several
   entities in one poll share a trip id, the modified one wins, then the newest entity
   timestamp, then the highest entity id. `entity_id`, `is_modified` and `affected_trip_id` are
   kept; use `affected_trip_id` to match a detoured trip to the static feed.
   Collisions, and how many had different predicted times, are printed per poll and totalled in
   `output/logs/trip_update_summary_YYYYMMDD.json`, so the "same times" assumption is checked
   every day.
   **Raw feed.** The untouched `tripupdates.pb` is saved once per 15 minutes to
   `output/logs/raw_pb/tripupdates_YYYYMMDDTHHMM.pb`. Never edit or overwrite these files.
3. Later (script to write once data exists): match each logged position to its trip's
   scheduled stop times and compute lateness per route, per hour of day.

## Outputs
| File | Meaning |
|---|---|
| `output/logs/vehicles_*.csv` | Raw position log, one file per day |
| `output/logs/trip_updates_*.csv` | Raw trip update log, one file per day: last passed and next stop per trip, raw arrival and departure times (POSIX seconds) and their scheduled times |
| `output/logs/trip_update_summary_*.json` | Daily totals: polls, rows, collisions, collisions with different times, skipped entities and stops |
| `output/logs/raw_pb/tripupdates_*.pb` | Untouched trip update feed, one per 15 minutes, read only |
| `output/route_reliability.csv` | (later) median and 90th percentile lateness per route and hour |

## Known limits of the trip update log
* **No delay in the logger.** Delay is not computed by the logger. The static feed downloaded
  2026-11-21 is expired and 0 of 35 live trips matched it. Delay is computed later in stage 04
  once a matching static feed exists.
* **Predictions, not observations.** A `last_passed` time is the agency's estimate or report,
  not verified arrival evidence. `next` times are forecasts. FR04.3 must say which source it used.

## Storage estimate
About 70 buses at peak, 2 polls a minute, roughly 18 hours a day: on the order of
150,000 rows (about 15 MB of CSV) per day. Fine for a laptop. Compress old days.
Trip updates: about 2 rows for each of about 250 trips per poll, on the order of 1 million rows
(about 100 MB of CSV) per day. Measured 2026-11-21: about 228 rows and 0.035 MB of CSV a poll,
roughly 75 MB a day. Raw feed copies: about 0.3 MB each, 4 an hour, roughly 22 MB a day.

## Server (D14)
**Logging ended 2026-12-22 (D18):** both services are stopped and disabled. The logs from
2026-11-21 to 2026-12-22 stay on the server; treat them as read only.

Both loggers ran on `jinn-vps` as systemd services `gt-vehicles` and `gt-trip_updates`
(started 2026-11-21), in `/root/guelph-transit`. Server timezone is America/Toronto. Logs are
on the server in `/root/guelph-transit/stages/04_realtime/output/logs/`, not on the laptop.
Follow the server rules in `CLAUDE.md`. Run these from the workspace root in PowerShell.

**Check** (read only):
```powershell
ssh jinn-vps "systemctl is-active gt-vehicles gt-trip_updates; journalctl -u gt-vehicles -n 5 --no-pager; journalctl -u gt-trip_updates -n 5 --no-pager; ls -la /root/guelph-transit/stages/04_realtime/output/logs; df -h /"
```
Both must say `active`, and the newest files must have been written in the last few minutes
(during service hours). A night gap of roughly 1 am to 6 am is normal: nothing is written when
no buses report.

**Count FR04.2** (read only, prints only; D16 and its note): weekdays logged per service period,
gaps over 30 min between 06:00 and 23:00 local, and period breaks when regular routes stop.
```powershell
ssh jinn-vps "cd /root/guelph-transit && python3 stages/04_realtime/scripts/check_coverage.py --start 2026-11-23 --end 2026-12-11"
```
Add `--feed-change YYYY-MM-DD` when a new static feed starts. Today's date shows a gap to 23:00
because the day is not over. Write the counts into `references/logging_notes.md`.

**Download** to a separate folder, so laptop logs are never overwritten:
```powershell
New-Item -ItemType Directory -Force stages\04_realtime\output\logs_server
scp -r "jinn-vps:/root/guelph-transit/stages/04_realtime/output/logs/*" stages\04_realtime\output\logs_server\
```

**Redeploy** after a code change is committed (ask Rajin first; this restarts the loggers):
```powershell
git archive --format=zip -o "$env:TEMP\guelph-transit.zip" HEAD
scp "$env:TEMP\guelph-transit.zip" jinn-vps:~/guelph-transit.zip
ssh jinn-vps "cd /root/guelph-transit && unzip -oq ~/guelph-transit.zip && .venv/bin/pip install -q --only-binary=:all: -r requirements.txt && .venv/bin/python tests/test_pipeline.py && systemctl restart gt-vehicles gt-trip_updates && systemctl is-active gt-vehicles gt-trip_updates"
```
Logs survive a redeploy, because `output/` contents are not in the archive. The services
restart only if every test passes. `unzip -o` overwrites files but does not delete files
removed from the repo; remove those by hand (ask Rajin first). The restart costs one or two
polls; the logger skips snapshots already written, so no duplicate rows.

## Checkpoint
* After the first day: are positions inside Guelph? Do `trip_id` values match the static feed?
