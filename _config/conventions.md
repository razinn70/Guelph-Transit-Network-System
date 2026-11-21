# Conventions

## Code
* Python 3.11+. Each script runs from the workspace root: `python stages/02_process/scripts/build_route_metrics.py`
* Shared helpers live in `shared/gtransit/`. Scripts add the workspace root to `sys.path`.
* Scripts take paths as arguments with sensible defaults. No hard coded absolute paths.
* Outputs are CSV for small tables (humans read them) and Parquet for large ones.

## Analysis honesty rules
* Call results **estimates**. Give a low, central and high value for anything in stage 06.
* Separate what the schedule says (GTFS) from what actually happened (realtime logs).
* Deadhead (buses driving empty to and from the garage) is **not** in GTFS. Any km figure
  from GTFS is revenue km only. Say so wherever km appears.
* A route "can be improved" only under a rule written down in `stages/05_optimize/CONTEXT.md`
  before the analysis runs. No moving the goalposts after seeing results.

## Writing
* Plain language. No hyphens or em dashes in prose written for Rajin; use commas or periods.
