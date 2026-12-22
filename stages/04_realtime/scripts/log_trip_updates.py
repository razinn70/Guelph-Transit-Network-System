"""Log Guelph Transit trip updates every N seconds into one CSV per day (FR04.4, D9, D11).

For each trip that has a vehicle assigned, keep two stops, chosen by time against the feed
header timestamp:
  * last_passed: the latest stop whose event time is at or before the feed timestamp
  * next:        the earliest stop whose event time is after the feed timestamp
The event time is arrival.time, or departure.time when arrival is missing. Stops that are
SKIPPED or NO_DATA, have no event time, or have no stop_sequence are not candidates.

Trip identity (D11). Guelph publishes detours as GTFS Realtime modified trips, often next to
the plain entity for the same trip. Each entity's trip id is `trip_properties.trip_id`, then
`trip.trip_id`, then `trip.modified_trip.affected_trip_id`. When several entities in one poll
give the same trip id (a collision), one is kept: modified beats plain, then the newest entity
timestamp, then the highest entity id. Every collision is counted, along with whether the
entities' chosen stop times differ, in the poll line and the daily summary
`trip_update_summary_YYYYMMDD.json`, so the "same times" assumption is checked continuously.
A new snapshot is counted once, even if it yields no rows; a replay after restart is not.

Raw times only. Delay is NOT computed here: it needs a static feed that matches the live trips,
and is worked out later in stage 04. A last_passed time is the agency's estimate or report,
not verified arrival evidence.

No duplicate (trip_id, stop_sequence, feed_timestamp) rows in a day's file, even across
restarts or a crash part way through a write: on start the file is cut back to its last
complete line, and its keys are loaded before anything new is written. If a write fails and
the keys cannot be reloaded either, nothing more is written until a reload succeeds (D12, P2).
The daily summary is changed in memory only after its file is saved (D12, P2).

The untouched feed is saved once per 15 minute slot to `output/logs/raw_pb/` (never edited,
never overwritten), so any parsing choice can be redone later.

Run it as a second process next to log_vehicles.py (from the workspace root):
    python stages/04_realtime/scripts/log_trip_updates.py                 # forever, every 30 s
    python stages/04_realtime/scripts/log_trip_updates.py --iterations 3  # quick test
    nohup python stages/04_realtime/scripts/log_trip_updates.py > trip_logger.out 2>&1 &
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402

# Must match `rt_trips` in _config/data_sources.md.
URL = "https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/tripupdate/tripupdates.pb"
FIELDS = ["polled_at", "feed_timestamp", "entity_id", "trip_id", "trip_id_source",
          "is_modified", "affected_trip_id", "route_id", "start_date", "start_time",
          "vehicle_id", "entity_timestamp", "role", "stop_sequence", "stop_id",
          "schedule_relationship", "arrival_time", "arrival_scheduled",
          "departure_time", "departure_scheduled"]
KEY = ("trip_id", "stop_sequence", "feed_timestamp")
COUNTERS = ["collisions", "collisions_times_differ", "no_trip_id", "no_stop_sequence"]
RAW_SLOT_MINUTES = 15


def _bump(stats: dict | None, name: str) -> None:
    if stats is not None:
        stats[name] = stats.get(name, 0) + 1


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
            _bump(stats, "no_stop_sequence")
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
    """(trip_id, start_date, start_time, trip_id_source) for a TripUpdate (D11).

    Order: trip_properties.trip_id (the trip actually running), trip.trip_id, then
    modified_trip.affected_trip_id. Blank trip_id when none is set.
    """
    t, p = tu.trip, tu.trip_properties
    m = t.modified_trip
    has_p = tu.HasField("trip_properties")
    if has_p and p.trip_id:
        return (p.trip_id, p.start_date or t.start_date or m.start_date,
                p.start_time or t.start_time or m.start_time, "trip_properties")
    if t.trip_id:
        return t.trip_id, t.start_date, t.start_time, "trip"
    if t.HasField("modified_trip") and m.affected_trip_id:
        return (m.affected_trip_id, m.start_date or t.start_date,
                m.start_time or t.start_time, "modified_trip")
    return "", t.start_date, t.start_time, ""


def _entity_rows(e, feed_ts: int, polled_at: str, STU, stats: dict | None) -> tuple[str, list[dict]]:
    tu = e.trip_update
    trip_id, start_date, start_time, id_source = trip_identity(tu)
    if not trip_id:
        return "", []
    is_mod = tu.trip.HasField("modified_trip")
    rows = []
    for role, stu in select_stops(tu, feed_ts, stats):
        arr, arr_s = _event(stu, "arrival")
        dep, dep_s = _event(stu, "departure")
        rows.append({
            "polled_at": polled_at,
            "feed_timestamp": feed_ts,
            "entity_id": e.id,
            "trip_id": trip_id,
            "trip_id_source": id_source,
            "is_modified": int(is_mod),
            "affected_trip_id": tu.trip.modified_trip.affected_trip_id if is_mod else "",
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
    return trip_id, rows


def _times(rows: list[dict]) -> tuple:
    """What a collision is compared on: the chosen stops and their predicted times."""
    return tuple(sorted((r["role"], r["stop_sequence"], r["arrival_time"], r["departure_time"])
                        for r in rows))


def parse(content: bytes, polled_at: str, stats: dict | None = None) -> list[dict]:
    """Decode one TripUpdates protobuf into flat rows (raw times, no delay)."""
    from google.transit import gtfs_realtime_pb2

    msg = gtfs_realtime_pb2.FeedMessage()
    msg.ParseFromString(content)
    feed_ts = msg.header.timestamp
    if stats is not None:
        stats["feed_timestamp"] = feed_ts
    STU = gtfs_realtime_pb2.TripUpdate.StopTimeUpdate
    groups: dict[str, list[tuple[tuple, list[dict]]]] = {}
    for e in msg.entity:
        if not e.HasField("trip_update") or not e.trip_update.HasField("vehicle"):
            continue
        tu = e.trip_update
        trip_id, rows = _entity_rows(e, feed_ts, polled_at, STU, stats)
        if not trip_id:  # cannot be keyed (FR04.4), so count it instead of colliding
            _bump(stats, "no_trip_id")
            continue
        rank = (tu.trip.HasField("modified_trip"),
                tu.timestamp if tu.HasField("timestamp") else 0, e.id)
        groups.setdefault(trip_id, []).append((rank, rows))

    out = []
    for entries in groups.values():
        if len(entries) > 1:
            _bump(stats, "collisions")
            if len({_times(rows) for _, rows in entries}) > 1:
                _bump(stats, "collisions_times_differ")
        out.extend(max(entries, key=lambda x: x[0])[1])
    return out


def day_path(folder: Path, day: str) -> Path:
    return folder / f"trip_updates_{day}.csv"


def summary_path(folder: Path, day: str) -> Path:
    return folder / f"trip_update_summary_{day}.json"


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


class KeyState(set):
    """The keys already in today's file, plus whether they are known to match the file.

    `valid` is False before the first load and after a failed write whose recovery also
    failed. `append()` reloads a not valid state from disk before writing anything.
    """

    def __init__(self, keys=(), valid: bool = True):
        super().__init__(keys)
        self.valid = valid


def _reload(keys: KeyState, path: Path) -> None:
    """Replace `keys` with what is on disk. On failure `keys` stays not valid and this raises."""
    keys.valid = False
    fresh = load_keys(path)
    keys.clear()
    keys.update(fresh)
    keys.valid = True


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


def append(rows: list[dict], folder: Path, keys: KeyState,
           day: str | None = None) -> tuple[Path, int]:
    """Append rows whose key is new, in one write. Updates `keys` in place.

    Keys are added only after the write is flushed to disk. If the write fails part way, the
    file's tail is repaired and `keys` is reloaded from what is actually on disk, so a retry
    writes exactly the rows that are missing. If that reload fails too, `keys` is marked not
    valid, and every later call reloads first and writes nothing until the reload succeeds.
    """
    path = day_path(folder, day or datetime.now().strftime("%Y%m%d"))
    if not keys.valid:
        _reload(keys, path)  # raises, writing nothing, while the file cannot be read
    fresh, seen = [], set()
    for r in rows:
        k = key_of(r)
        if k not in keys and k not in seen:
            seen.add(k)
            fresh.append(r)
    if not fresh:
        return path, 0
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    if not path.exists() or path.stat().st_size == 0:
        w.writeheader()
    w.writerows(fresh)
    try:
        with open(path, "a", newline="") as f:
            f.write(buf.getvalue())
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        _reload(keys, path)  # repairs the tail, then reads back what persisted
        raise
    keys.update(seen)
    return path, len(fresh)


def load_summary(folder: Path, day: str) -> dict:
    """Today's running totals, so a restart carries on counting instead of starting at 0."""
    base = {"date": day, "polls_counted": 0, "rows_written": 0, "last_feed_timestamp": 0,
            **{k: 0 for k in COUNTERS}}
    path = summary_path(folder, day)
    if path.exists():
        try:
            base.update(json.loads(path.read_text()))
        except ValueError:  # unreadable after a crash: keep the zeros, say so
            base["note"] = "previous summary unreadable, totals restarted"
    return base


def update_summary(summary: dict, folder: Path, stats: dict, written: int) -> None:
    """Add one new feed snapshot to the totals and replace the file atomically.

    Records the snapshot's feed timestamp, so a replay of the same snapshot after a restart is
    recognised (see handle_poll) and not counted twice.

    The new totals are built on a copy and adopted only after the file is saved, so a failed
    save leaves `summary` as it was and a replay of the snapshot is still counted (D12, P2).
    """
    new = dict(summary)
    new["polls_counted"] += 1
    new["last_feed_timestamp"] = int(stats.get("feed_timestamp", 0))
    new["rows_written"] += written
    for k in COUNTERS:
        new[k] += stats.get(k, 0)
    new["updated_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = summary_path(folder, new["date"])
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(new, indent=2))
    os.replace(tmp, path)
    summary.clear()
    summary.update(new)


def save_raw(content: bytes, folder: Path, now: datetime | None = None) -> Path | None:
    """Save the untouched feed once per 15 minute slot. Never overwrites an existing file."""
    now = now or datetime.now()
    slot = now.replace(minute=now.minute - now.minute % RAW_SLOT_MINUTES, second=0, microsecond=0)
    path = folder / f"tripupdates_{slot.strftime('%Y%m%dT%H%M')}.pb"
    try:
        with open(path, "xb") as f:
            f.write(content)
    except FileExistsError:
        return None
    return path


def handle_poll(content: bytes, polled_at: str, folder: Path, keys: KeyState, summary: dict,
                last_ts: int | None, day: str) -> tuple[str | None, int]:
    """Parse, write and count one fetched feed. Returns (poll line or None, feed timestamp).

    Duplicates are recognised by the feed header timestamp, not by the rows, so a new snapshot
    with no usable stops still has its collisions and skips counted. The summary counts the
    snapshot's rows that are on disk after the write (new plus already present), so a replay
    after a failed summary save does not undercount; the poll line shows rows newly written.
    """
    stats: dict = {}
    rows = parse(content, polled_at, stats)
    ts = stats["feed_timestamp"]
    if ts == last_ts:  # same snapshot as the last poll in this run
        return None, ts
    path, written = append(rows, folder, keys, day)
    if ts > summary.get("last_feed_timestamp", 0):  # not a replay after a restart
        on_disk = len({key_of(r) for r in rows})  # append() succeeded, so all are on disk
        update_summary(summary, folder, stats, on_disk)
    extra = "".join(f", {stats[k]} {label} skipped" for k, label in
                    [("no_stop_sequence", "stops without stop_sequence"),
                     ("no_trip_id", "trips without any trip id")] if stats.get(k))
    line = (f"{polled_at} {written:4d} rows ({len(rows)} parsed, "
            f"{stats.get('collisions', 0)} collisions, "
            f"{stats.get('collisions_times_differ', 0)} with different times, "
            f"{len(content) / 1e6:.2f} MB feed){extra} -> {path.name}")
    return line, ts


def main() -> None:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--interval", type=int, default=30, help="seconds between polls")
    ap.add_argument("--iterations", type=int, default=0, help="0 means run forever")
    args = ap.parse_args()

    folder = stage_output("04", "logs")
    raw_folder = stage_output("04", "logs", "raw_pb")
    day = datetime.now().strftime("%Y%m%d")
    keys = KeyState(valid=False)  # loaded by the first append()
    summary = load_summary(folder, day)
    n, last_ts = 0, None
    while True:
        polled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            today = datetime.now().strftime("%Y%m%d")
            if today != day:
                new_summary = load_summary(folder, today)  # if this fails, keep the old day
                day, keys, summary = today, KeyState(valid=False), new_summary
            r = requests.get(args.url, timeout=20)
            r.raise_for_status()
            raw = save_raw(r.content, raw_folder)
            line, last_ts = handle_poll(r.content, polled_at, folder, keys, summary, last_ts, day)
            if line:
                print(line + (f" + {raw.name}" if raw else ""), flush=True)
        except Exception as e:  # keep logging through network blips; append() resyncs keys
            print(f"{polled_at} error: {e}", flush=True)
        n += 1
        if args.iterations and n >= args.iterations:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
