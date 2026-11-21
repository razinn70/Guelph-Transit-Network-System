# Stage 04: Realtime (Layer 2 contract)

**Requirements:** FR04.1 to FR04.3 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Record what buses actually do, so the analysis is not based on the timetable alone.

## Inputs
| Input | Where |
|---|---|
| Vehicle positions feed | URL in `_config/data_sources.md` |
| Static GTFS (for matching trips) | `stages/01_acquire/output/gtfs_latest.zip` |

## Process
1. **Start now:** `python stages/04_realtime/scripts/log_vehicles.py`
   Polls every 30 s, writes `output/logs/vehicles_YYYYMMDD.csv`. Skips duplicate snapshots.
   Aim for at least 4 weeks of weekday data inside one service period.
2. Later (script to write once data exists): match each logged position to its trip's
   scheduled stop times and compute lateness per route, per hour of day.

## Outputs
| File | Meaning |
|---|---|
| `output/logs/vehicles_*.csv` | Raw position log, one file per day |
| `output/route_reliability.csv` | (later) median and 90th percentile lateness per route and hour |

## Storage estimate
About 70 buses at peak, 2 polls a minute, roughly 18 hours a day: on the order of
150,000 rows (about 15 MB of CSV) per day. Fine for a laptop. Compress old days.

## Checkpoint
* After the first day: are positions inside Guelph? Do `trip_id` values match the static feed?
