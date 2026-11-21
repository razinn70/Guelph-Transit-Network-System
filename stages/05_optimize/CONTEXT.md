# Stage 05: Optimize (Layer 2 contract)

**Requirements:** FR05.1 to FR05.4 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Identify routes where the same riders could be served with fewer bus km, and estimate how many.

## Inputs
| Input | Where |
|---|---|
| Route metrics | `stages/02_process/output/route_metrics.csv` |
| Coverage | `stages/03_spatial/output/route_coverage.csv` (and population when ready) |
| Reliability | `stages/04_realtime/output/route_reliability.csv` (when ready) |
| Ridership by route | Pending city data request. Until then, a proxy, labelled as such |

## Rules for "can be improved" (write these down BEFORE running anything)
This section is the part to settle with the faculty advisor. Draft candidates:

1. **Frequency right sizing.** Trips per hour well above what the demand proxy supports.
2. **Overlap.** Unique share below a threshold AND a parallel route within 400 m for most of the length.
3. **Circuity.** Route km divided by straight line end to end distance is far above the network median.
4. **Scheduling slack.** Realtime data shows buses consistently early or holding at timepoints,
   meaning running time (and possibly vehicles) could be cut.
5. **Block efficiency (OR-Tools).** Re-chain trips into vehicle blocks to cut deadhead and
   layover km. Formulated as a vehicle scheduling problem with time windows.

## Lessons from YYC Bus Audit (why this stage is stricter)
The Calgary estimate (someone else's project) was a first pass. For Guelph:
* Every candidate gets a **sensitivity range** (vary thresholds, report low and high).
* A **holdout check:** tune on one service period, test whether the same routes flag in the next.
* Coverage constraint: no change may leave a stop with no service within 400 m.

## Outputs
| File | Meaning |
|---|---|
| `output/candidates.csv` | Route, rule triggered, km saved low / central / high |
| `output/method.md` | Thresholds, solver settings, what was assumed |

## Checkpoint
* Review every flagged route by hand against the map before stage 06 uses it.
