# Stage 03: Spatial (Layer 2 contract)

**Requirements:** FR03.1 to FR03.4 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Attach geography to each route: which streets it uses, which wards and census areas it
serves, how many people live within walking distance, and how much of its area no other
route covers.

## Inputs
| Input | Where |
|---|---|
| Static GTFS | `stages/01_acquire/output/gtfs_latest.zip` |
| Route metrics | `stages/02_process/output/route_metrics.csv` |
| Wards GeoJSON | `references/wards.geojson` (download from explore.guelph.ca) |
| Street centrelines | `references/streets.geojson` (download from explore.guelph.ca) |
| Census 2021 DA boundaries and population | `references/census/` (Statistics Canada) |

## Process
1. `python stages/03_spatial/scripts/route_coverage.py --wards references/wards.geojson`
   Stops per route, 400 m catchment area, share in each ward, and **unique share**
   (part of the catchment no other route covers).
2. Next (to write): population in each catchment using area weighted DA population.
3. Next (to write): snap each shape to street centrelines to list the streets per route.

## Outputs
| File | Meaning |
|---|---|
| `output/route_coverage.csv` | Coverage metrics per route |
| `output/route_population.csv` | (next) residents within 400 m per route |

## Checkpoint
* Routes with very low unique share overlap heavily with others. These are the first
  candidates for stage 05, but overlap alone does not mean waste (trunk corridors overlap on purpose).
