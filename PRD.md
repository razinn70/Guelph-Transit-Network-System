# PRD: Guelph Transit Network Analysis

| Field | Value |
|---|---|
| Owner | Rajin Uddin (B.Comp. Computer Science, University of Guelph) |
| Faculty advisor | Dr. Luiza Antonie, CIS*4020 (invited, reply pending) |
| Builder | Rajin, with Claude as coding assistant |
| PRD version | 1.2, 2026-12-22 (FR04.2, FR05.4, SM4, M5 changed: logging ended, Fall data only, D18). 1.1, 2026-11-21 (FR04.4 added, D9) |
| Status | Stages 01 and 02 ran on real data. Realtime logging ended 2026-12-22 (D18); see `STATE.md` |
| Inspiration | YYC Bus Audit by Blessing Udor (City of Calgary). Not Rajin's work. Always credit it |

This file says **what** the project must deliver and **how we know it is done**.
`CLAUDE.md` says how to work. `CONTEXT.md` says where each task goes.
`STATE.md` says where we are right now. If two files disagree, see section 11.

---

## 1. Problem

Guelph Transit publishes its schedules and live bus positions as open data, but nobody outside
the City has measured which routes use more bus kilometres than their coverage needs.
YYC Bus Audit did this for Calgary and estimated about 10% fewer km a year was possible, but
it gave single numbers with no uncertainty and no check that results hold over time.

## 2. Goal

Produce an open, reproducible analysis that answers:

> **Which Guelph Transit routes could keep the same coverage with fewer annual revenue km,
> and what would that save in diesel, CO2 and dollars, with a low, central and high estimate?**

## 3. Success metrics (the project is successful when all are true)

| ID | Metric | Target |
|---|---|---|
| SM1 | Pipeline runs end to end from a fresh clone with one command per stage | 100% of stages 01 to 07 |
| SM2 | Every reported saving has a low, central and high value | 100% of numbers in stage 06 output |
| SM3 | Every conversion factor has a cited source | 0 rows marked "Needs source" in `assumptions.md` |
| SM4 | Results are stable: routes flagged on holdout period A are tested on period B (FR05.4) | Overlap rate reported, whatever it is |
| SM5 | Faculty advisor has reviewed the method in `stages/05_optimize/CONTEXT.md` | Yes, before stage 05 runs |
| SM6 | Results shared with the City of Guelph | Report sent by 2027-03-31 |

## 4. Non goals (do not build these)

* Not a rider trip planner or a "where is my bus" app. One already exists (guelph-transit-map.ca).
* Not a recommendation to the City to cut service. Outputs are estimates for discussion.
* No personal data. No rider accounts, no tracking of individuals.
* No redesign of the whole network. Changes are judged route by route.
* No deadhead (garage to route) estimates unless the City supplies data.

## 5. Users

| User | Needs |
|---|---|
| Rajin | A working pipeline he fully understands and can explain line by line |
| Dr. Antonie | A clear, defensible method she can critique quickly |
| City of Guelph staff | Credible numbers with stated assumptions, on a map they can open |
| Future Claude sessions | To resume work without re explaining anything (see section 10) |

## 6. Data

| Key | Source | Status |
|---|---|---|
| `gtfs_static` | gismaps.guelph.ca GTFS zip | URL confirmed |
| `rt_vehicles`, `rt_trips` | glphprdtmgtfs.glphtrpcloud.com | URLs **unverified** (FR01.3 verifies) |
| `rt_alerts` | same host | URL confirmed |
| `wards`, `streets` | explore.guelph.ca | Manual download |
| `census_da` | Statistics Canada 2021, DA level | Manual download |
| `ridership_route` | City of Guelph | **Not public.** Request planned |

The full registry is `_config/data_sources.md`. A source not listed there may not be used.

## 7. Functional requirements

Format: **ID, requirement, acceptance test.** A requirement is done only when its test passes
and Rajin has reviewed it. Stage folders own the details. These are the contract.

### Stage 01 Acquire
| ID | Requirement | Acceptance test |
|---|---|---|
| FR01.1 | Download the static GTFS feed and keep an untouched dated copy | `output/raw/gtfs_YYYYMMDD.zip` exists, and its sha256 is in `feed_manifest.json` |
| FR01.2 | Validate required GTFS files and report the service period | Script exits non zero if a required file is missing. Prints start and end dates |
| FR01.3 | Confirm all three realtime feeds respond | `snapshot_realtime.py` prints OK with more than 0 entities for all 3, during service hours |

### Stage 02 Process
| ID | Requirement | Acceptance test |
|---|---|---|
| FR02.1 | Trips, service hours and annual revenue km per route | `route_metrics.csv` has one row per `route_id` in `routes.txt` that has trips |
| FR02.2 | Trip length from shapes, with a stop distance fallback | `trips_using_stop_fallback` column present. Fallback count reported in `summary.json` |
| FR02.3 | Correct calendar handling (exceptions, times past 24:00) | `tests/test_pipeline.py` passes |
| FR02.4 | Sanity bounds | Every route's `avg_speed_kmh` is between 10 and 40, or the outlier is explained in checkpoint notes |

### Stage 03 Spatial
| ID | Requirement | Acceptance test |
|---|---|---|
| FR03.1 | 400 m stop catchment and unique coverage share per route | `route_coverage.csv` has `catchment_km2` and `unique_share` for every route |
| FR03.2 | Share of each route's catchment in each ward | One `share_in_<ward>` column per ward, with each row summing to about 1 |
| FR03.3 | Residents within 400 m per route (area weighted 2021 DA population) | `route_population.csv` exists. Total across unique areas is at most Guelph's census population |
| FR03.4 | Streets used by each route | `route_streets.csv` lists street names per route |

### Stage 04 Realtime
| ID | Requirement | Acceptance test |
|---|---|---|
| FR04.1 | Log vehicle positions every 30 s, skipping duplicate snapshots | Daily CSV in `output/logs/`. No two rows share both `feed_timestamp` and `vehicle_id` |
| FR04.2 | 15 weekdays of logs in one service period: Fall 2026, 2026-11-23 to 2026-12-11 (period 1 under the D16 rule). Lowered from 20 because logging ended on 2026-12-22 (D18) | `check_coverage.py --start 2026-11-23 --end 2026-12-11` reports one period of 15 weekdays. The count, the flagged days and the shortfall against the original 20 are written in `references/logging_notes.md`. FR04.3 reports the number of observations behind each route and hour |
| FR04.3 | Lateness per route and hour | `route_reliability.csv` with median and 90th percentile lateness per route and hour |
| FR04.4 | Log trip updates every 30 s: for each trip with a vehicle, the last passed stop and the next stop, chosen by time against the feed timestamp | Daily `trip_updates_YYYYMMDD.csv`, at most 2 rows per trip per poll, no duplicate (`trip_id`, `stop_sequence`, `feed_timestamp`) rows, including across restarts |

### Stage 05 Optimize
| ID | Requirement | Acceptance test |
|---|---|---|
| FR05.1 | Rules for "can be improved" written **before** the analysis runs | Rules section of `stages/05_optimize/CONTEXT.md` is dated and committed before `candidates.csv` first exists (check git log) |
| FR05.2 | Each candidate route gets a rule, km saved low, central and high | `candidates.csv` has those columns, with no blanks |
| FR05.3 | Coverage constraint | No proposed change leaves a currently served stop without service within 400 m. A check script asserts this |
| FR05.4 | Holdout validation within Fall 2026 (D18): period A is 2026-11-23 to 2026-12-04 (10 weekdays), period B is 2026-12-07 to 2026-12-11 (5 weekdays) | Rules set on A only, and committed before any result on B exists (check git log). Overlap of flagged routes between A and B reported in `method.md`. Optional extra check: schedule based rules rerun on a later archived static feed |

### Stage 06 Impact
| ID | Requirement | Acceptance test |
|---|---|---|
| FR06.1 | Convert km to litres, tonnes CO2 and dollars, low, central and high | `impact.csv` has 9 value columns |
| FR06.2 | Every factor sourced | `assumptions.md` has a source on every row |

### Stage 07 Map
| ID | Requirement | Acceptance test |
|---|---|---|
| FR07.1 | One self contained HTML map with routes, stops, candidates and live buses | `output/index.html` opens offline (except live layer and base tiles) |
| FR07.2 | Attribution and caveats visible | City licence line and "estimates, revenue km only" are shown on the map |

### Stage 08 Outreach
| ID | Requirement | Acceptance test |
|---|---|---|
| FR08.1 | Professor email and brief | Sent. Date recorded in `STATE.md` |
| FR08.2 | Ridership data request to the City | Sent. Date recorded |
| FR08.3 | Final report for the City | Sent by 2027-03-31 |

## 8. Non functional requirements

| ID | Requirement |
|---|---|
| NF1 | Python 3.11+, dependencies pinned in `requirements.txt` |
| NF2 | Runs on Windows (Rajin's laptop) and Linux (SoCS server) |
| NF3 | Each stage runs in under 10 minutes on a laptop, except the logger |
| NF4 | `python tests/test_pipeline.py` passes before every commit |
| NF5 | All length and area math in EPSG:26917 |
| NF6 | No downloaded data in git. Code, docs and outreach drafts only |
| NF7 | Plain language in all written output. No hyphens or em dashes in prose written for Rajin |

## 9. Milestones

| ID | Milestone | Target date | Depends on |
|---|---|---|---|
| M1 | Real data runs through stages 01 to 03 | 2026-11-24 | none |
| M2 | Logger running continuously | 2026-11-24 | FR01.3 |
| M3 | Email sent to Dr. Antonie | 2026-11-24 | M1 (to have real numbers ready) |
| M4 | Advisor meeting held, rules for stage 05 locked | 2026-12-11 | M3 |
| M5 | 15 weekdays of logs in one period (FR04.2, D18) | 2026-12-11, met with the Fall logs | M2 (logging ended 2026-12-22, D18) |
| M6 | Stages 05 and 06 complete | 2027-02-28 | M4, M5 |
| M7 | Map and report shared with the City | 2027-03-31 | M6 |
| M8 | Final write up | 2027-04-30 | M7 |

## 10. Resume protocol (how Rajin and Claude hand work to each other)

The goal: **any session, by either person, can start cold and continue in under 2 minutes.**

### 10.1 The files that carry state
| File | Holds | Who updates it | When |
|---|---|---|---|
| `STATE.md` | Where we are now: current milestone, stage states, next action, blockers, whose turn | Whoever ends a session | End of every session |
| `DECISIONS.md` | Every decision that changes scope, method or data, with date and reason | Whoever made the decision | When it is made |
| `logs/sessions.md` | One short entry per session (append only) | Whoever ends a session | End of every session |
| `stages/*/references/checkpoint_notes.md` | What Rajin saw when reviewing a stage | Rajin | At each checkpoint |

### 10.2 Starting a Claude session
Rajin pastes this as the first message:
```
Resume the Guelph transit project. Read in order: CLAUDE.md, STATE.md, PRD.md,
CONTEXT.md, then the CONTEXT.md of the stage named in STATE.md "Next action".
Tell me in 3 lines: where we are, what you will do, and anything blocking.
Then do only that. Stop at the checkpoint.
```
Claude must not start work before giving the 3 line summary.

### 10.3 Ending any session (Rajin or Claude)
1. `python tests/test_pipeline.py` passes.
2. Update `STATE.md`: stage states, **Next action** (one concrete task, one owner), blockers.
3. Append one entry to `logs/sessions.md` using its template.
4. Add any decisions to `DECISIONS.md`.
5. Commit: `git add -A` then `git commit -m "<stage>: <what changed>"`, then push.

If Claude cannot reach the repo, it gives Rajin the updated `STATE.md` and log entry to paste.

### 10.4 Ownership of the next action
`STATE.md` names one owner for the next action: **Rajin** (run, review, download, email) or
**Claude** (write or fix code, draft text). Claude never marks a checkpoint as reviewed. Only Rajin does.

## 11. Source of truth (when files disagree)

1. `STATE.md` wins on **current status**.
2. `PRD.md` wins on **scope and acceptance tests**.
3. A stage's `CONTEXT.md` wins on **how that stage works**.
4. `DECISIONS.md` wins on **anything decided after this PRD was written**. Fold the change
   into this PRD at the next version bump.
5. `CLAUDE.md` wins on **working rules**.

A change to scope, a requirement, or a milestone date requires: a line in `DECISIONS.md`,
an edit here, and a version bump in the header table.

## 12. Risks

| Risk | Likelihood | Effect | Mitigation |
|---|---|---|---|
| Realtime URLs wrong or change | Medium | No reliability data | FR01.3 checks on day one. Mobility Database and Transitland list current URLs |
| Logger gaps (laptop sleeps, network) | High | Fewer usable days | Run on SoCS server if allowed. Log gaps in notes. Need the FR04.2 days, not perfect days |
| No route level ridership | High | Demand is a proxy | Label every result as proxy based. City data request (FR08.2) |
| Advisor says no or no reply | Medium | Weaker method review | Follow up after 7 to 10 days. Ask a second faculty member if needed |
| Schedule change mid logging | Certain at term boundaries | Logs and GTFS mismatch | Store the GTFS feed for each period. Match logs only to their own period |
| Results tuned to look good | Medium | Loss of credibility | FR05.1 locks rules before results exist |
| Misattributing the Calgary work | Low if rules followed | Serious credibility damage | Credit Blessing Udor everywhere Calgary is mentioned |

## 13. Open questions (answer, then log in DECISIONS.md)

| ID | Question | Owner | Needed by |
|---|---|---|---|
| Q1 | Is a demand proxy acceptable, or wait for City ridership? | Dr. Antonie | M4 |
| Q2 | Bootstrap intervals or sensitivity sweep? | Dr. Antonie | M4 |
| Q3 | Can the logger run on the SoCS server? | Rajin (ask SoCS help desk) | M2 |
| Q4 | Reuse a map library (folium) or hand built Leaflet page? | Rajin and Claude | before stage 07 |
| Q5 | Is this an independent study for credit in Winter 2027? | Dr. Antonie | M4 |
