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

## Checkpoint
* After the first day: are positions inside Guelph? Do `trip_id` values match the static feed?
