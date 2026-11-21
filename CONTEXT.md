# Task Routing (Layer 1)

Find the task, go to that stage, read its `CONTEXT.md`, and do only that.

| If the task is about... | Go to | Reads from |
|---|---|---|
| Downloading or refreshing data | `stages/01_acquire/` | the internet |
| Trips, service hours, kilometres per route | `stages/02_process/` | `01_acquire/output/` |
| Streets, wards, neighbourhoods, census, who a route serves | `stages/03_spatial/` | `01`, `02` outputs |
| Live bus positions, lateness, on time performance | `stages/04_realtime/` | `01_acquire/output/` |
| Which routes can be improved and how | `stages/05_optimize/` | `02`, `03`, `04` outputs |
| Fuel, CO2, cost savings | `stages/06_impact/` | `05_optimize/output/` |
| Building or changing the map | `stages/07_map/` | any output |
| Emails, the professor, the city, LinkedIn, reports | `stages/08_outreach/` | final outputs |

## Execution order

```
01 acquire ──> 02 process ──> 03 spatial ──┐
     │                                      ├──> 05 optimize ──> 06 impact ──> 07 map
     └──────> 04 realtime (runs for weeks) ─┘                                    │
                                                                   08 outreach <─┘
```

Stage 04 starts early because it needs weeks of live data before it is useful.

## Status

Status lives in `STATE.md` only (one place, so it never goes stale in two places).
Requirements and acceptance tests for each stage live in `PRD.md` section 7.
