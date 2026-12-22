"""Count logged weekdays per service period for FR04.2, under the D16 rule. Read only.

Reads the daily `vehicles_YYYYMMDD.csv` and `trip_updates_YYYYMMDD.csv` logs, prints one line
per weekday and a summary per service period, and writes nothing. Standard library only, so it
runs with the system `python3` on jinn-vps next to the live logs.

Per weekday:
  * whether both log files exist (a day counts for FR04.2 only if both do)
  * polls in each log, and the longest gap between polls inside the check window
  * gaps over the limit (flagged; the day still counts: "20 days, not 20 perfect days")
  * operating routes: routes with at least one vehicle row on a trip
Gaps use `polled_at` (UTC, as the loggers write it) converted to America/Toronto. The day is
the file's date, which already follows Guelph time (D14).

Service periods (D16, with the D16 note of 2026-12-22):
  * A period's regular routes are the routes operating on at least 4 of its first 5 weekdays
    with logs. A first-5 day missing a regular route is flagged but cannot end the period.
    Until 5 such days exist, no change can be detected.
  * A day is a change if a regular route does not operate on it.
  * A period ends when 2 or more weekdays in a row are changes; the new period starts on the
    first of them. A single change day stays in the period and is flagged.
  * A route outside the regular set that operates on 5 weekdays in a row also ends the period;
    the new period starts on the first of those 5 days.
  * A `--feed-change` date always starts a new period (a new static feed); a weekend date
    starts it on the next weekday.
  * A weekday without both logs is unknown: it is not counted and neither starts nor ends a
    period, and it does not interrupt a run of change days.

Usage (from the workspace root):
    python3 stages/04_realtime/scripts/check_coverage.py --start 2026-11-23 --end 2026-12-18
"""
from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Toronto")
LOGS = Path(__file__).resolve().parents[1] / "output" / "logs"
LOG_KINDS = ("vehicles", "trip_updates")
REGULAR_DAYS = 5   # weekdays used to fix a period's regular routes
REGULAR_MIN = 4    # a regular route runs on at least this many of them
BREAK_RUN = 2      # change days in a row that end a period
NEW_ROUTE_RUN = 5  # weekdays in a row a new route must run to end a period


def weekdays(start: date, end: date) -> list[date]:
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(days=1)
    return out


def _poll_times(path: Path, routes_too: bool) -> tuple[list[datetime], set[str]]:
    """Distinct poll times (local) and, if asked, the routes with a vehicle on a trip."""
    polls, routes = set(), set()
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            polls.add(r["polled_at"])
            if routes_too and r["route_id"] and r["trip_id"]:
                routes.add(r["route_id"])
    times = sorted(datetime.fromisoformat(p).astimezone(TZ) for p in polls)
    return times, routes


def _gaps(times: list[datetime], d: date, window: tuple[int, int], limit_min: float):
    lo = datetime(d.year, d.month, d.day, window[0], tzinfo=TZ)
    hi = datetime(d.year, d.month, d.day, window[1], tzinfo=TZ)
    pts = [lo] + [t for t in times if lo <= t <= hi] + [hi]
    pairs = list(zip(pts, pts[1:]))
    longest = max((b - a).total_seconds() / 60 for a, b in pairs)
    over = [(a, b) for a, b in pairs if (b - a).total_seconds() / 60 > limit_min]
    return longest, over


def scan_day(logs: Path, d: date, window=(6, 23), limit_min: float = 30) -> dict:
    """Everything the report needs about one weekday."""
    day = {"date": d, "present": True, "polls": {}, "longest": {}, "gaps": {}, "routes": None}
    for kind in LOG_KINDS:
        path = logs / f"{kind}_{d:%Y%m%d}.csv"
        if not path.exists():
            day["present"] = False
            continue
        times, routes = _poll_times(path, kind == "vehicles")
        day["polls"][kind] = len(times)
        day["longest"][kind], day["gaps"][kind] = _gaps(times, d, window, limit_min)
        if kind == "vehicles":
            day["routes"] = routes
    if not day["present"]:
        day["routes"] = None
    return day


def assign_periods(days: list[dict], feed_changes: set[date] = frozenset()) -> list[list[dict]]:
    """Split the weekdays into service periods (D16 note). Sets `change` and `missing` per day.

    A feed change dated on a weekend or on a day outside the scan starts the new period on the
    next scanned weekday. Each period's first day carries its `regular` route set once known.
    """
    for n, d in enumerate(days):
        d["index"], d["change"], d["missing"] = n, False, []
    bounds = set()
    for f in feed_changes:
        later = [d["index"] for d in days if d["date"] >= f]
        if later:
            bounds.add(later[0])

    periods: list[list[dict]] = []
    state: dict = {}

    def start() -> None:
        periods.append([])
        state.update(regular=None, run=[], new_run={})

    def baseline(known: list[dict]) -> set[str]:
        """Routes on at least REGULAR_MIN of the first REGULAR_DAYS known days; flag the rest."""
        first = known[:REGULAR_DAYS]
        counts: dict[str, int] = {}
        for x in first:
            for r in x["routes"]:
                counts[r] = counts.get(r, 0) + 1
        regular = {r for r, c in counts.items() if c >= REGULAR_MIN}
        for x in first:  # odd days inside the baseline are flagged, never a break
            x["missing"] = sorted(regular - x["routes"])
            x["change"] = bool(x["missing"])
        periods[-1][0]["regular"] = sorted(regular)
        # A new route whose run began inside the baseline keeps its true first day: seed its
        # run with the baseline days at the end of the baseline on which it operated.
        runs = {}
        for r in set().union(*(x["routes"] for x in first)) - regular:
            run = []
            for x in reversed(first):
                if r not in x["routes"]:
                    break
                run.insert(0, x["index"])
            if run:
                runs[r] = run
        state["new_run"] = runs
        return regular

    start()
    i = 0
    while i < len(days):
        d = days[i]
        if i in bounds and periods[-1] and periods[-1][0]["index"] != i:
            start()
        periods[-1].append(d)
        i += 1
        if d["routes"] is None:  # unknown day: not counted, no effect on the rule
            continue
        known = [x for x in periods[-1] if x["routes"] is not None]
        if state["regular"] is None:
            if len(known) == REGULAR_DAYS:
                state["regular"] = baseline(known)
            continue
        regular = state["regular"]
        d["missing"] = sorted(regular - d["routes"])
        d["change"] = bool(d["missing"])
        state["run"] = state["run"] + [d["index"]] if d["change"] else []
        new_run = {r: state["new_run"].get(r, []) + [d["index"]] for r in d["routes"] - regular}
        state["new_run"] = new_run
        firsts = [run[0] for run in new_run.values() if len(run) >= NEW_ROUTE_RUN]
        if len(state["run"]) >= BREAK_RUN:
            firsts.append(state["run"][0])
        if firsts:
            # Move the days from the first changed day on into a new period and rescan them.
            first = min(firsts)
            periods[-1] = [x for x in periods[-1] if x["index"] < first]
            for x in days[first:i]:
                x["change"], x["missing"] = False, []
            start()
            i = first
    return [p for p in periods if p]


def report(days: list[dict], periods: list[list[dict]], limit_min: float) -> list[str]:
    lines, prev = [], None
    for d in days:
        if not d["present"]:
            lines.append(f"{d['date']} {d['date']:%a} MISSING log file(s): "
                         + ", ".join(k for k in LOG_KINDS if k not in d["polls"]))
            continue
        gaps = "; ".join(f"{k} {a:%H:%M}-{b:%H:%M}" for k in LOG_KINDS for a, b in d["gaps"][k])
        flags = []
        if gaps:
            flags.append(f"gap over {limit_min:g} min: {gaps}")
        if d.get("change"):
            flags.append("regular routes absent: " + " ".join(d["missing"]))
        diff = ""
        if prev is not None:
            plus = sorted(d["routes"] - prev)
            minus = sorted(prev - d["routes"])
            diff = " ".join([f"+{r}" for r in plus] + [f"-{r}" for r in minus])
        prev = d["routes"]
        lines.append(
            f"{d['date']} {d['date']:%a} polls vehicles={d['polls']['vehicles']} "
            f"trip_updates={d['polls']['trip_updates']} longest_gap_min="
            f"{max(d['longest'].values()):.1f} routes={len(d['routes'])}"
            + (f" vs previous weekday: {diff}" if diff else "")
            + (f"  FLAG {' | '.join(flags)}" if flags else ""))
    lines.append("")
    for n, p in enumerate(periods, 1):
        counted = [d for d in p if d["present"]]
        flagged = [d for d in counted if d.get("change") or any(d["gaps"].values())]
        lines.append(f"Period {n}: {p[0]['date']} to {p[-1]['date']}, {len(counted)} weekdays "
                     f"counted for FR04.2, {len(flagged)} flagged"
                     + (f" ({', '.join(str(d['date']) for d in flagged)})" if flagged else ""))
        if p[0].get("regular") is not None:
            lines.append(f"  regular routes ({len(p[0]['regular'])}): {' '.join(p[0]['regular'])}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--logs", type=Path, default=LOGS)
    ap.add_argument("--start", type=date.fromisoformat, required=True)
    ap.add_argument("--end", type=date.fromisoformat, required=True)
    ap.add_argument("--window", default="6-23", help="check window, local hours, for example 6-23")
    ap.add_argument("--gap", type=float, default=30, help="gap limit in minutes")
    ap.add_argument("--feed-change", type=date.fromisoformat, action="append", default=[],
                    help="date a new static feed starts (repeatable)")
    args = ap.parse_args()
    window = tuple(int(x) for x in args.window.split("-"))
    days = [scan_day(args.logs, d, window, args.gap) for d in weekdays(args.start, args.end)]
    periods = assign_periods(days, set(args.feed_change))
    print(f"Window {window[0]:02d}:00 to {window[1]:02d}:00 America/Toronto, gap limit "
          f"{args.gap:g} min, logs {args.logs}")
    print("\n".join(report(days, periods, args.gap)))


if __name__ == "__main__":
    main()
