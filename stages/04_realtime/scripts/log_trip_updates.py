"""Log Guelph Transit trip updates every N seconds into one CSV per day (FR04.4, D9).

For each trip that has a vehicle assigned, keep two stops, chosen by time against the feed
header timestamp:
  * last_passed: the latest stop whose event time is at or before the feed timestamp
  * next:        the earliest stop whose event time is after the feed timestamp
The event time is arrival.time, or departure.time when arrival is missing. Stops that are
SKIPPED or NO_DATA, have no event time, or have no stop_sequence are not candidates.

Raw times only. Delay is NOT computed here: it needs a static feed that matches the live trips,
and is worked out later in stage 04. A last_passed time is the agency's estimate or report,
not verified arrival evidence.

No duplicate (trip_id, stop_sequence, feed_timestamp) rows in a day's file, even across
restarts or a crash part way through a write: on start the file is cut back to its last
complete line, and its keys are loaded before anything new is written.

Run it as a second process next to log_vehicles.py (from the workspace root):
    python stages/04_realtime/scripts/log_trip_updates.py                 # forever, every 30 s
    python stages/04_realtime/scripts/log_trip_updates.py --iterations 3  # quick test
    nohup python stages/04_realtime/scripts/log_trip_updates.py > trip_logger.out 2>&1 &
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402

# Must match `rt_trips` in _config/data_sources.md.
URL = "https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/tripupdate/tripupdates.pb"
FIELDS = ["polled_at", "feed_timestamp", "trip_id", "trip_id_source", "route_id",
          "start_date", "start_time",
          "vehicle_id", "entity_timestamp", "role", "stop_sequence", "stop_id",
          "schedule_relationship", "arrival_time", "arrival_scheduled",
          "departure_time", "departure_scheduled"]
KEY = ("trip_id", "stop_sequence", "feed_timestamp")


def _event(stu, name: str) -> tuple[object, object]:
    """(time, scheduled_time) of the arrival or departure event, blank when absent."""
    if not stu.HasField(name):
        return "", ""
    ev = getattr(stu, name)
    return (ev.time if ev.HasField("time") else "",
            ev.scheduled_time if ev.HasField("scheduled_time") else "")


def select_stops(trip_update, feed_ts: int, stats: dict | None = None) -> list[tuple[str, object]]:
    """Return [(role, stop_time_update)] for the last passed and next stop (at most 2)."""
    STU = type(trip_update).StopTimeUpdate
    excluded = {STU.SKIPPED, STU.NO_DATA}
    cands = []
    for stu in trip_update.stop_time_update:
        if stu.schedule_relationship in excluded:
            continue
        t = _event(stu, "arrival")[0]
        if t == "":
            t = _event(stu, "departure")[0]
        if t == "":
            continue
        if not stu.HasField("stop_sequence"):
            if stats is not None:
                stats["no_stop_sequence"] = stats.get("no_stop_sequence", 0) + 1
            continue
        cands.append((t, stu.stop_sequence, stu))
    past = [c for c in cands if c[0] <= feed_ts]
    future = [c for c in cands if c[0] > feed_ts]
    out = []
    if past:
        out.append(("last_passed", max(past, key=lambda c: (c[0], c[1]))[2]))
    if future:
        out.append(("next", min(future, key=lambda c: (c[0], c[1]))[2]))
    return out


def trip_identity(tu) -> tuple[str, str, str, str]:
    """(trip_id, start_date, start_time, trip_id_source) for a TripUpdate.

    Guelph publishes detoured trips as GTFS Realtime modified trips: `trip.trip_id` is blank
    and the static trip is named in `trip.modified_trip.affected_trip_id` (preferred, it matches
    the static feed) or `trip_properties.trip_id`. Returns a blank trip_id when none is set.
    """
    t = tu.trip
    if t.trip_id:
        return t.trip_id, t.start_date, t.start_time, "trip"
    if t.HasField("modified_trip") and t.modified_trip.affected_trip_id:
        m = t.modified_trip
        return (m.affected_trip_id, m.start_date or t.start_date,
                m.start_time or t.start_time, "modified_trip")
    if tu.HasField("trip_properties") and tu.trip_properties.trip_id:
        p = tu.trip_properties
        return p.trip_id, p.start_date or t.start_date, p.start_time or t.start_time, \
            "trip_properties"
    return "", t.start_date, t.start_time, ""


def parse(content: bytes, polled_at: str, stats: dict | None = None) -> list[dict]:
    """Decode one TripUpdates protobuf into flat rows (raw times, no delay)."""
    from google.transit import gtfs_realtime_pb2

    msg = gtfs_realtime_pb2.FeedMessage()
    msg.ParseFromString(content)
    feed_ts = msg.header.timestamp
    STU = gtfs_realtime_pb2.TripUpdate.StopTimeUpdate
    rows = []
    for e in msg.entity:
        if not e.HasField("trip_update"):
            continue
        tu = e.trip_update
        if not tu.HasField("vehicle"):
            continue
        trip_id, start_date, start_time, id_source = trip_identity(tu)
        if not trip_id:  # cannot be keyed (FR04.4), so count it instead of colliding
            if stats is not None:
                stats["no_trip_id"] = stats.get("no_trip_id", 0) + 1
            continue
        for role, stu in select_stops(tu, feed_ts, stats):
            arr, arr_s = _event(stu, "arrival")
            dep, dep_s = _event(stu, "departure")
            rows.append({
                "polled_at": polled_at,
                "feed_timestamp": feed_ts,
                "trip_id": trip_id,
                "trip_id_source": id_source,
                "route_id": tu.trip.route_id,
                "start_date": start_date,
                "start_time": start_time,
                "vehicle_id": tu.vehicle.id,
                "entity_timestamp": tu.timestamp if tu.HasField("timestamp") else "",
                "role": role,
                "stop_sequence": stu.stop_sequence,
                "stop_id": stu.stop_id,
                "schedule_relationship": STU.ScheduleRelationship.Name(stu.schedule_relationship),
                "arrival_time": arr,
                "arrival_scheduled": arr_s,
                "departure_time": dep,
                "departure_scheduled": dep_s,
            })
    return rows


def day_path(folder: Path, day: str) -> Path:
    return folder / f"trip_updates_{day}.csv"


def key_of(row: dict) -> tuple[str, str, str]:
    return tuple(str(row[k]) for k in KEY)


def repair_tail(path: Path) -> None:
    """Cut the file back to its last complete line (drops a row half written by a crash)."""
    if not path.exists():
        return
    with open(path, "rb+") as f:
        data = f.read()
        if data and not data.endswith(b"\n"):
            f.truncate(data.rfind(b"\n") + 1)  # rfind -1 gives 0: empty file


def load_keys(path: Path) -> set:
    """Repair the file's tail, then return the keys of every complete row already in it."""
    repair_tail(path)
    keys = set()
    if not path.exists() or path.stat().st_size == 0:
        return keys
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            keys.add(key_of(row))
    return keys


def append(rows: list[dict], folder: Path, keys: set, day: str | None = None) -> tuple[Path, int]:
    """Append rows whose key is new, in one write. Updates `keys` in place."""
    path = day_path(folder, day or datetime.now().strftime("%Y%m%d"))
    fresh = []
    for r in rows:
        k = key_of(r)
        if k not in keys:
            keys.add(k)
            fresh.append(r)
    if not fresh:
        return path, 0
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    if not path.exists() or path.stat().st_size == 0:
        w.writeheader()
    w.writerows(fresh)
    with open(path, "a", newline="") as f:
        f.write(buf.getvalue())
        f.flush()
        os.fsync(f.fileno())
    return path, len(fresh)


def main() -> None:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--interval", type=int, default=30, help="seconds between polls")
    ap.add_argument("--iterations", type=int, default=0, help="0 means run forever")
    args = ap.parse_args()

    folder = stage_output("04", "logs")
    day = datetime.now().strftime("%Y%m%d")
    keys = load_keys(day_path(folder, day))
    n, last_ts = 0, None
    while True:
        polled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            today = datetime.now().strftime("%Y%m%d")
            if today != day:
                day, keys = today, load_keys(day_path(folder, today))
            r = requests.get(args.url, timeout=20)
            r.raise_for_status()
            stats: dict = {}
            rows = parse(r.content, polled_at, stats)
            ts = rows[0]["feed_timestamp"] if rows else None
            if rows and ts != last_ts:  # skip duplicate snapshots
                path, written = append(rows, folder, keys, day)
                extra = "".join(f", {stats[k]} {label} skipped" for k, label in
                                [("no_stop_sequence", "stops without stop_sequence"),
                                 ("no_trip_id", "trips without any trip id")] if stats.get(k))
                print(f"{polled_at} {written:4d} rows ({len(rows)} parsed, "
                      f"{len(r.content) / 1e6:.2f} MB feed){extra} -> {path.name}", flush=True)
                last_ts = ts
        except Exception as e:  # keep logging through network blips
            print(f"{polled_at} error: {e}", flush=True)
        n += 1
        if args.iterations and n >= args.iterations:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
