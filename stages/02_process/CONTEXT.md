# Stage 02: Process (Layer 2 contract)

**Requirements:** FR02.1 to FR02.4 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Turn the schedule into one table that says, for every route, how much service it runs:
trips, service hours, and scheduled revenue kilometres per year.

## Inputs
| Input | Where |
|---|---|
| Static GTFS | `stages/01_acquire/output/gtfs_latest.zip` |
| Conventions | `_config/conventions.md` |

## Process
`python stages/02_process/scripts/build_route_metrics.py`

1. Expand the service calendar into the real dates each `service_id` runs.
2. Trip length: from `shapes.txt` geometry projected to EPSG:26917. If a trip has no shape,
   fall back to straight lines between its stops (flagged in the output).
3. Trip duration: first departure to last arrival in `stop_times.txt` (handles times past 24:00).
4. Annualize: each trip's km times the days its service runs in the feed window, scaled to 365 days.

## Outputs
| File | Meaning |
|---|---|
| `output/trip_metrics.csv` | One row per trip: route, km, minutes, days active in the feed window |
| `output/route_metrics.csv` | One row per route: weekday trips, annual trips, annual revenue km, annual service hours, average speed |
| `output/summary.json` | System totals plus the feed window used |

## Known limits (must be repeated wherever these numbers are used)
* **Revenue km only.** Deadhead to and from the garage is not in GTFS. Real fleet km is higher.
* **Annualizing one term.** A Winter term feed run for 365 days overstates university routes
  (the U routes) that cut back in summer. Fix: combine Fall, Winter and Summer feeds from the
  Mobility Database archive (feed mdb-3140) once stage 01 has them.

## Checkpoint
* Do the top routes by km match intuition (99 Mainline should be near the top)?
* `avg_speed_kmh` must be between 10 and 40 km/h for every route (pass or fail, FR02.4), unless
  the outlier is explained in `references/checkpoint_notes.md`. 15 to 30 km/h is the typical
  range; routes outside it are flagged for Rajin's review, not failures.
* How many trips used the stop distance fallback?
* How many trips are `invalid_duration` (fewer than 2 stop times, or zero duration)? Their km
  count, but they are left out of service hours and `avg_speed_kmh` (D10). A route where every
  trip is invalid has a blank speed.
