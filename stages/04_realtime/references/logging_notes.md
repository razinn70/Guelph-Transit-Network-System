Logging started: 2026-11-21 at [7:22pm] on my laptop.

2026-11-21 21:07: moved both loggers to jinn-vps. Laptop logs from 19:22 to 21:07 kept as a separate test run.

## 2026-12-22: FR04.2 check on jinn-vps (read only, by Claude)
Counted on the server, not from the partial laptop copy in `output/logs_server/`. Nothing was
written on the server. Check window for gaps: 06:00 to 23:00 local (Claude's assumption). A gap
is time between two written polls. Limit 30 minutes.

| Date | Day | Vehicle polls | Trip update polls | Longest gap (min) | Flag |
|---|---|---|---|---|---|
| 2026-11-23 | Mon | 2399 | 2833 | 1.5 | |
| 2026-11-24 | Tue | 2557 | 2828 | 1.5 | |
| 2026-11-25 | Wed | 2599 | 2833 | 1.5 | |
| 2026-11-26 | Thu | 2596 | 2819 | 1.5 | |
| 2026-11-27 | Fri | 2605 | 2833 | 1.5 | |
| 2026-11-30 | Mon | 2427 | 2827 | 1.0 | 8 routes absent from the feed, cause unknown |
| 2026-12-01 | Tue | 2359 | 2827 | 1.5 | |
| 2026-12-02 | Wed | 2602 | 2815 | 1.5 | |
| 2026-12-03 | Thu | 2623 | 2825 | 1.5 | |
| 2026-12-04 | Fri | 2582 | 2799 | 2.0 | |
| 2026-12-07 | Mon | 2449 | 2761 | 2.0 | |
| 2026-12-08 | Tue | 2202 | 2767 | 91.2 (vehicles) | Vehicle gap 14:19 to 15:50 |
| 2026-12-09 | Wed | 2607 | 2771 | 1.6 | |
| 2026-12-10 | Thu | 2583 | 2781 | 1.5 | |
| 2026-12-11 | Fri | 2602 | 2770 | 1.5 | |
| 2026-12-14 | Mon | 2229 | 2765 | 2.0 | Reduced service starts |
| 2026-12-15 | Tue | 2360 | 2771 | 1.5 | Reduced service |
| 2026-12-16 | Wed | 2350 | 2756 | 28.8 | Reduced service; agency 500, 503, 404 errors |
| 2026-12-17 | Thu | 2595 | 2835 | 1.0 | Reduced service |
| 2026-12-18 | Fri | 2364 | 2840 | 1.0 | Reduced service |

Notes:
* All 20 weekdays from Nov 23 to Dec 18 have both a vehicle file and a trip update file.
* Dec 8: the vehicle log has no rows from 14:19 to 15:50. The trip update log has no gap then,
  and the journal shows no errors. `log_vehicles.py` skips empty or repeated snapshots without
  printing, so the vehicle feed most likely froze at the agency. The day still counts.
* Restarts: the automatic `apt-daily-upgrade` restarted both loggers on Nov 27, Dec 1 and Dec 9,
  around 06:30. Each cost about one poll. No person restarted them.
* Dec 14 service change: routes 3007, 3008, 3009, 3010, 3017, 3019, 3023 and 3032 stop running.
  In the raw feed for Dec 16 at 12:00, 235 of their trips are `CANCELED` and none has a vehicle.
  Trip ids are the same as before (about 90% shared with Nov 23), so the timetable did not change;
  those routes were cancelled. Routes seen per weekday: 27 to 30 up to Dec 11, 21 to 22 from
  Dec 14. Dec 21 and 22 look the same as Dec 14 to 18.
* Nov 30: the same 8 routes do not appear in the feed at all that day. Cause unknown.
* Trip update rows per poll fell from about 335 to about 185 starting Dec 8 (daily totals in the
  summary files). Recorded only, not explained.

Result (D16): FR04.2 is **not met** in Fall. One service period, Nov 23 to Dec 11, gives
15 weekdays (14 without Nov 30). Dec 14 to 18 is a separate reduced block of 5 weekdays. The
Winter term is the FR04.2 period. Fall logs are kept as a second period (FR05.4, SM4).


## 2026-12-22: logging ended (D18)
Rajin stopped and disabled both loggers on jinn-vps on 2026-12-22 (last rows written 15:02,
services stopped 15:03). Logs cover 2026-11-21 to 2026-12-22, about 4.9 GB, all on the server.
FR04.2 is now 15 weekdays in one service period, 2026-11-23 to 2026-12-11 (period 1 under the
D16 rule, confirmed by `check_coverage.py`). Flagged days: 2026-11-30 (routes 3007 to 3010
absent) and 2026-12-08 (vehicle gap 14:19 to 15:50). Shortfall against the original target:
5 weekdays (15 of 20). FR05.4 holdout: A = 2026-11-23 to 2026-12-04, B = 2026-12-07 to 2026-12-11.
