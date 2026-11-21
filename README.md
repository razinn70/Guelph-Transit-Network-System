# Guelph Transit Network Analysis

Which Guelph Transit routes could keep the same coverage with fewer bus kilometres?
Built as an ICM workspace: start with `CLAUDE.md`, then `CONTEXT.md`.

## Quick start (on your own machine)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python tests/make_fixture.py && python tests/test_pipeline.py     # offline check, should print 4 PASS

python stages/01_acquire/scripts/fetch_gtfs.py           # real Guelph feed
python stages/01_acquire/scripts/snapshot_realtime.py    # check the live feeds respond
python stages/02_process/scripts/build_route_metrics.py  # route_metrics.csv
python stages/03_spatial/scripts/route_coverage.py       # route_coverage.csv
python stages/04_realtime/scripts/log_vehicles.py        # leave running for weeks
```

Contains information licensed under the Open Government Licence, City of Guelph.
