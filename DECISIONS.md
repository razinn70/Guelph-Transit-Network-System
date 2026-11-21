# Decision Log (append only, newest at the bottom)

Format: `D<number> | date | decision | reason | who | affects`

| ID | Date | Decision | Reason | Who | Affects |
|---|---|---|---|---|---|
| D1 | 2026-11-15 | Build as an ICM workspace with numbered stages and checkpoints | Rajin's chosen method. Makes work resumable and reviewable | Rajin | Whole repo |
| D2 | 2026-11-15 | Projected CRS EPSG:26917 for all length and area math | Degrees cannot measure distance | Claude | All stages |
| D3 | 2026-11-15 | Report revenue km only | Deadhead is not in GTFS | Claude | 02, 05, 06 |
| D4 | 2026-11-15 | 400 m stop catchment | Common transit planning walk distance to a local stop | Claude | 03, 05 |
| D5 | 2026-11-16 | Calgary work is credited to Blessing Udor (YYC Bus Audit), never claimed | It is not Rajin's work | Rajin | 08, all writing |
| D6 | 2026-11-16 | Ask Dr. Luiza Antonie (CIS*4020) to advise | Her research is data integration and classification | Rajin | 05, 08 |
| D7 | 2026-11-17 | Add PRD, STATE, DECISIONS and session log for resuming work | Hand off between Rajin and Claude sessions | Rajin | Whole repo |
| D8 | 2026-11-21 | Claude Code builds, Codex reviews (read only), via `codex exec` and `logs/agent_channel.md` | Second model catches errors; one editor avoids conflicts | Rajin | Whole repo |
| D9 | 2026-11-21 | Add FR04.4: log trip updates (`rt_trips`) every 30 s, for each trip with a vehicle the last passed and next stop chosen by time against the feed timestamp, crash safe with no duplicate keys across restarts. Raw times only, no delay in the logger. PRD to v1.1 | Supports FR04.3 lateness from the agency's own times. Delay waits for a static feed that matches live trips (the 2026-11-21 feed is expired, 0 of 35 live trips matched) | Rajin | 04, PRD |
| D10 | 2026-11-21 | Stage 02 flags trips with fewer than 2 stop times or zero duration as `invalid_duration`. Their km count, but they are excluded from service hours and `avg_speed_kmh` | Hogg Midday routes 2870 and 2871 have one stop time per trip, giving infinite speed (FR02.4) | Rajin | 02 |
