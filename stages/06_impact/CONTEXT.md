# Stage 06: Impact (Layer 2 contract)

**Requirements:** FR06.1 to FR06.2 in `PRD.md` section 7. A stage is done only when every acceptance test passes and Rajin has reviewed it. After the checkpoint, update `STATE.md`.

## Purpose
Convert km saved into diesel, CO2 and dollars, with honest ranges.

## Inputs
| Input | Where |
|---|---|
| Candidate savings | `stages/05_optimize/output/candidates.csv` |
| Conversion factors | `references/assumptions.md` (every factor needs a source) |

## Process
`litres = km × L/100km ÷ 100`, `CO2 t = litres × kg/L ÷ 1000`, `cost = litres × $/L`.
Run with low, central and high factors. Report all three.

## Outputs
| File | Meaning |
|---|---|
| `output/impact.csv` | km, litres, tonnes CO2, dollars, each with low / central / high |

## Checkpoint
* Is every factor sourced? Is Guelph's fleet mix (any non diesel buses) reflected?
