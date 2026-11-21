# Stage 01: Acquire (Layer 2 contract)

**Requirements:** FR01.1 to FR01.3 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Get a clean, dated copy of every dataset in `_config/data_sources.md` onto disk.

## Inputs
| Input | Where |
|---|---|
| Source URLs | `_config/data_sources.md` |
| Manual downloads (streets, wards, census) | Put files in `references/manual/` by hand |

## Process
1. `python stages/01_acquire/scripts/fetch_gtfs.py`
   Downloads the static feed, saves it as `output/raw/gtfs_YYYYMMDD.zip`, validates that the
   required files exist, prints the service date range, and copies it to `output/gtfs_latest.zip`.
2. `python stages/01_acquire/scripts/snapshot_realtime.py`
   Pulls one snapshot of vehicle positions, trip updates and alerts. Proves the feeds work.
   (The long running logger lives in stage 04.)

## Outputs
| File | Meaning |
|---|---|
| `output/raw/gtfs_YYYYMMDD.zip` | Untouched download, never edited |
| `output/gtfs_latest.zip` | Copy of the newest feed. Later stages read this |
| `output/feed_manifest.json` | Download time, size, sha256, service date range, row counts |
| `output/realtime_snapshot_*.json` | One decoded snapshot of each realtime feed |

## Checkpoint (stop here for review)
* Does the service date range cover today? If not, the city has a newer feed or a gap.
* Row counts look sane (Guelph has about 30 routes and about 700+ stops)?
* Did all three realtime feeds return entities?
