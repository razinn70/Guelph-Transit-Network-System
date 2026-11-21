# Stage 07: Map (Layer 2 contract)

**Requirements:** FR07.1 to FR07.2 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
One interactive map anyone can open: routes coloured by a chosen metric, stops, live buses,
and flagged candidates with their estimated savings.

## Inputs
| Input | Where |
|---|---|
| Shapes and stops | `stages/01_acquire/output/gtfs_latest.zip` |
| Metrics | outputs of stages 02, 03, 05, 06 |
| Live positions | realtime feed (direct) |

## Process
To decide: reuse the Calgary map code (fastest, consistent look) or rebuild. Layers:
routes by annual km, routes by unique coverage, candidate routes, live vehicles, ward outlines.

## Outputs
| File | Meaning |
|---|---|
| `output/index.html` | Self contained map, publishable |

## Checkpoint
* Attribution line present. Every number on the map traces to a stage output.
