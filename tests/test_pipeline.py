"""Offline checks. Run from the workspace root: python tests/test_pipeline.py"""
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared"))
sys.path.insert(0, str(ROOT / "stages" / "04_realtime" / "scripts"))

from gtransit.gtfs import Feed, gtfs_time_to_seconds  # noqa: E402

FIX = ROOT / "tests" / "fixtures" / "mini_gtfs"


def test_times_past_midnight():
    assert gtfs_time_to_seconds("24:03:00") == 24 * 3600 + 180


def test_calendar_exceptions():
    active = Feed.load(FIX).active_dates()
    weekdays = active[active.service_id == "WKDY"]
    assert len(weekdays) == 19, len(weekdays)  # 20 weekdays minus the removed holiday


def test_route_metrics(tmp="/tmp/gt_test_out"):
    subprocess.run([sys.executable, "stages/02_process/scripts/build_route_metrics.py",
                    "--gtfs", str(FIX), "--out", tmp], cwd=ROOT, check=True,
                   capture_output=True)
    r = pd.read_csv(f"{tmp}/route_metrics.csv", dtype={"route_id": str}).set_index("route_id")
    assert r.loc["99", "weekday_trips"] == 2
    assert 5.9 < r.loc["99", "avg_trip_km"] < 6.5  # shape length, Central to Clair
    assert r.loc["50U", "trips_using_stop_fallback"] == 2
    assert 10 < r.loc["99", "avg_speed_kmh"] < 30


def test_realtime_parse():
    from google.transit import gtfs_realtime_pb2
    from log_vehicles import parse

    msg = gtfs_realtime_pb2.FeedMessage()
    msg.header.gtfs_realtime_version = "2.0"
    msg.header.timestamp = 1763241120
    e = msg.entity.add(id="1")
    e.vehicle.vehicle.id = "bus_701"
    e.vehicle.trip.trip_id = "T99_1"
    e.vehicle.trip.route_id = "99"
    e.vehicle.position.latitude = 43.54
    e.vehicle.position.longitude = -80.24
    rows = parse(msg.SerializeToString(), "2026-11-15T21:12:00+00:00")
    assert rows[0]["vehicle_id"] == "bus_701" and rows[0]["route_id"] == "99"
    assert abs(rows[0]["lat"] - 43.54) < 1e-4


def test_invalid_duration():
    """D10: single stop trips keep their km but not their hours or speed."""
    import json
    import tempfile

    out = tempfile.mkdtemp(prefix="gt_invalid_")
    subprocess.run([sys.executable, "stages/02_process/scripts/build_route_metrics.py",
                    "--gtfs", str(FIX), "--out", out], cwd=ROOT, check=True,
                   capture_output=True)
    r = pd.read_csv(f"{out}/route_metrics.csv", dtype={"route_id": str}).set_index("route_id")
    t = pd.read_csv(f"{out}/trip_metrics.csv", dtype={"route_id": str}).set_index("trip_id")
    assert r.loc["HM", "invalid_duration_trips"] == 1
    assert r.loc["HZ", "invalid_duration_trips"] == 1
    assert r.loc["99", "invalid_duration_trips"] == 0
    # HM: km from both trips, hours and speed from the valid trip only (same as a route 99 trip).
    assert abs(r.loc["HM", "annual_revenue_km"] - 2 * t.loc["THM_1", "annual_km"]) < 0.1
    assert abs(r.loc["HM", "annual_service_hours"] - t.loc["THM_1", "annual_hours"]) < 0.1
    assert abs(r.loc["HM", "avg_speed_kmh"] - t.loc["THM_1", "km"] / (22 / 60)) < 0.1
    # HZ: km counted, no hours, speed blank instead of infinite.
    assert r.loc["HZ", "annual_revenue_km"] > 0 and r.loc["HZ", "annual_service_hours"] == 0
    assert pd.isna(r.loc["HZ", "avg_speed_kmh"])
    assert json.loads((Path(out) / "summary.json").read_text())["invalid_duration_trips"] == 2


def _trip_update_feed(feed_ts=1000):
    """Synthetic TripUpdates feed covering the FR04.4 stop selection cases."""
    from google.transit import gtfs_realtime_pb2 as rt

    STU = rt.TripUpdate.StopTimeUpdate
    msg = rt.FeedMessage()
    msg.header.gtfs_realtime_version = "2.0"
    msg.header.timestamp = feed_ts

    def add(trip_id, vehicle, stops, eid=None):
        tu = msg.entity.add(id=eid or trip_id).trip_update
        tu.trip.trip_id = trip_id
        tu.trip.route_id = "99"
        if vehicle:
            tu.vehicle.id = vehicle
        for seq, arr, dep, rel in stops:
            s = tu.stop_time_update.add()
            if seq is not None:
                s.stop_sequence = seq
            s.stop_id = f"S{seq}"
            if arr is not None:
                s.arrival.time = arr
                s.arrival.scheduled_time = arr - 60
            if dep is not None:
                s.departure.time = dep
            if rel is not None:
                s.schedule_relationship = rel
    # A: retained old stop (1), last passed (2), skipped stop (3), no time (4), next (5), later (6)
    add("A", "bus_1", [(1, 900, 900, None), (2, 990, 995, None), (3, 999, None, STU.SKIPPED),
                       (4, None, None, None), (5, 1030, 1035, None), (6, 1100, 1100, None)])
    add("B", None, [(1, 900, 900, None), (2, 1100, 1100, None)])          # no vehicle
    add("C", "bus_3", [(7, None, 1010, None), (8, 1200, 1200, STU.NO_DATA)])  # departure only
    add("D", "bus_4", [])                                                  # empty updates
    add("E", "bus_5", [(None, 1050, 1050, None), (9, 950, 950, None)])     # missing sequence
    # F: detoured trip published as a modified trip (blank trip.trip_id), as Guelph does.
    add("", "bus_6", [(3, 1040, 1040, None)], eid="F_ent")
    f = msg.entity[-1].trip_update
    f.trip.ClearField("route_id")
    f.trip.modified_trip.affected_trip_id = "F"
    f.trip.modified_trip.start_date = "20261121"
    f.trip_properties.trip_id = "F_new"
    # G: vehicle but no trip id anywhere: cannot be keyed.
    add("", "bus_7", [(4, 1040, 1040, None)], eid="G_ent")
    msg.entity[-1].trip_update.trip.ClearField("route_id")

    def modified(trip_id, vehicle, stops, eid):
        """Modified version of a plain trip, keyed by trip_properties as Guelph publishes it."""
        add("", vehicle, stops, eid=eid)
        tu = msg.entity[-1].trip_update
        tu.trip.modified_trip.affected_trip_id = trip_id
        tu.trip_properties.trip_id = trip_id
    # H: plain and modified versions of one trip with different predicted times: modified wins.
    add("H", "bus_8", [(5, 1040, 1040, None)], eid="H_plain")
    modified("H", "bus_8", [(5, 1045, 1045, None)], eid="H_mod")
    # I: plain and modified versions with the same times.
    add("I", "bus_9", [(6, 1050, 1050, None)], eid="I_plain")
    modified("I", "bus_9", [(6, 1050, 1050, None)], eid="I_mod")
    return msg.SerializeToString()


def test_trip_update_parse():
    from log_trip_updates import parse

    stats = {}
    rows = parse(_trip_update_feed(), "2026-11-21T20:00:00+00:00", stats)
    by_trip = {}
    for r in rows:
        by_trip.setdefault(r["trip_id"], {})[r["role"]] = r
    # B no vehicle, D no updates, G no id. F is keyed on its running id from trip_properties.
    assert set(by_trip) == {"A", "C", "E", "F_new", "H", "I"}, by_trip.keys()
    f = by_trip["F_new"]["next"]
    assert f["trip_id_source"] == "trip_properties" and f["affected_trip_id"] == "F"
    assert f["is_modified"] == 1 and f["entity_id"] == "F_ent" and f["start_date"] == "20261121"
    a_next = by_trip["A"]["next"]
    assert a_next["trip_id_source"] == "trip" and a_next["is_modified"] == 0
    assert a_next["affected_trip_id"] == ""
    assert stats["no_trip_id"] == 1  # G
    # Collisions: one row set per trip, modified wins, times compared.
    assert len([r for r in rows if r["trip_id"] == "H"]) == 1
    assert by_trip["H"]["next"]["entity_id"] == "H_mod" and by_trip["H"]["next"]["arrival_time"] == 1045
    assert by_trip["I"]["next"]["entity_id"] == "I_mod"
    assert stats["collisions"] == 2 and stats["collisions_times_differ"] == 1
    assert all(len(v) <= 2 for v in by_trip.values())
    a = by_trip["A"]
    assert a["last_passed"]["stop_sequence"] == 2 and a["next"]["stop_sequence"] == 5
    assert a["last_passed"]["arrival_time"] == 990 and a["last_passed"]["arrival_scheduled"] == 930
    assert "delay_s" not in a["next"]  # raw times only (D9)
    c = by_trip["C"]
    assert set(c) == {"next"} and c["next"]["stop_sequence"] == 7  # departure fallback, NO_DATA out
    assert c["next"]["arrival_time"] == "" and c["next"]["departure_time"] == 1010
    e = by_trip["E"]
    assert set(e) == {"last_passed"} and e["last_passed"]["stop_sequence"] == 9
    assert stats["no_stop_sequence"] == 1


def test_trip_update_no_duplicates_across_restart():
    import csv
    import tempfile

    from log_trip_updates import FIELDS, KeyState, append, day_path, key_of, load_keys, parse

    folder = Path(tempfile.mkdtemp(prefix="gt_tu_"))
    day = "20261121"
    path = day_path(folder, day)
    poll1 = parse(_trip_update_feed(1000), "t1")
    poll2 = parse(_trip_update_feed(1030), "t2")

    keys = KeyState(load_keys(path))
    append(poll1, folder, keys, day)
    append(poll1, folder, keys, day)                       # same poll twice in one run
    keys = KeyState(load_keys(path))                       # clean restart
    append(poll1, folder, keys, day)
    # Crash part way through a row of poll 2: the key columns are on disk, the rest is not.
    with open(path, "a", newline="") as f:
        f.write("t2,1030,A,A,trip,0,,99,,,bus_1,,last_passed,2,S")
    keys = KeyState(load_keys(path))                       # restart repairs the tail
    append(poll2, folder, keys, day)                       # replay poll 2
    append(poll2, folder, keys, day)

    with open(path, newline="") as f:
        lines = list(csv.reader(f))
    assert lines[0] == FIELDS
    assert all(len(line) == len(FIELDS) for line in lines), "a damaged row survived"
    with open(path, newline="") as f:
        got = [key_of(r) for r in csv.DictReader(f)]
    assert len(got) == len(set(got)) == len(poll1) + len(poll2)


def test_trip_update_summary_and_raw_pb():
    import tempfile
    from datetime import datetime

    from log_trip_updates import load_summary, save_raw, update_summary

    folder = Path(tempfile.mkdtemp(prefix="gt_tus_"))
    s = load_summary(folder, "20261121")
    update_summary(s, folder, {"collisions": 2, "collisions_times_differ": 1,
                               "feed_timestamp": 1000}, written=10)
    s = load_summary(folder, "20261121")                   # restart keeps the totals
    update_summary(s, folder, {"collisions": 1, "feed_timestamp": 1030}, written=5)
    s = load_summary(folder, "20261121")
    assert (s["polls_counted"], s["rows_written"], s["collisions"],
            s["collisions_times_differ"], s["last_feed_timestamp"]) == (2, 15, 3, 1, 1030)

    t = datetime(2026, 11, 21, 16, 7)
    first = save_raw(b"feed-a", folder, t)
    again = save_raw(b"feed-b", folder, datetime(2026, 11, 21, 16, 14))   # same slot
    later = save_raw(b"feed-c", folder, datetime(2026, 11, 21, 16, 15))   # next slot
    assert first.name == "tripupdates_20261121T1600.pb" and again is None
    assert first.read_bytes() == b"feed-a"                 # never overwritten
    assert later.name == "tripupdates_20261121T1615.pb"


def test_trip_update_write_failure_then_retry():
    """FR04.4: a failed write must not leave keys behind that block the retry."""
    import builtins
    import tempfile
    from unittest import mock

    import log_trip_updates as ltu

    poll = ltu.parse(_trip_update_feed(1000), "t1")
    real_open = builtins.open

    def failing_append_open(file, mode="r", *a, **kw):
        if "a" in mode:
            raise OSError("disk full")
        return real_open(file, mode, *a, **kw)

    # Case 1: nothing reaches the disk.
    folder = Path(tempfile.mkdtemp(prefix="gt_fail1_"))
    keys = ltu.KeyState(ltu.load_keys(ltu.day_path(folder, "20261121")))
    with mock.patch("builtins.open", failing_append_open):
        try:
            ltu.append(poll, folder, keys, "20261121")
            raise AssertionError("expected the write to fail")
        except OSError:
            pass
    assert keys == set()
    _, n = ltu.append(poll, folder, keys, "20261121")      # retry
    assert n == len(poll)

    # Case 2: the rows reach the disk but the flush to disk reports an error.
    folder = Path(tempfile.mkdtemp(prefix="gt_fail2_"))
    keys = ltu.KeyState(ltu.load_keys(ltu.day_path(folder, "20261121")))
    with mock.patch.object(ltu.os, "fsync", side_effect=OSError("io error")):
        try:
            ltu.append(poll, folder, keys, "20261121")
            raise AssertionError("expected the flush to fail")
        except OSError:
            pass
    assert len(keys) == len(poll)                          # resynced from what is on disk
    _, n = ltu.append(poll, folder, keys, "20261121")
    assert n == 0
    got = pd.read_csv(ltu.day_path(folder, "20261121"), dtype=str)
    assert len(got) == len(poll) and not got.duplicated(list(ltu.KEY)).any()


def test_trip_update_empty_poll_still_counted():
    """A new snapshot with no usable stops keeps its diagnostics; a replay is not recounted."""
    import tempfile

    from google.transit import gtfs_realtime_pb2 as rt

    import log_trip_updates as ltu

    STU = rt.TripUpdate.StopTimeUpdate
    msg = rt.FeedMessage()
    msg.header.gtfs_realtime_version = "2.0"
    msg.header.timestamp = 2000
    for eid, modified in [("J_plain", False), ("J_mod", True)]:
        tu = msg.entity.add(id=eid).trip_update
        tu.vehicle.id = "bus_10"
        if modified:
            tu.trip.modified_trip.affected_trip_id = "J"
            tu.trip_properties.trip_id = "J"
        else:
            tu.trip.trip_id = "J"
        s = tu.stop_time_update.add(stop_sequence=1, stop_id="S1")
        s.schedule_relationship = STU.SKIPPED
        s = tu.stop_time_update.add(stop_id="S2")          # no stop_sequence
        s.arrival.time = 2100
    content = msg.SerializeToString()

    folder = Path(tempfile.mkdtemp(prefix="gt_empty_"))
    day = "20261121"
    keys, summary = ltu.KeyState(ltu.load_keys(ltu.day_path(folder, day))), ltu.load_summary(folder, day)
    line, ts = ltu.handle_poll(content, "t1", folder, keys, summary, None, day)
    assert line is not None and "1 collisions" in line and ts == 2000
    s = ltu.load_summary(folder, day)
    assert (s["polls_counted"], s["rows_written"], s["collisions"], s["no_stop_sequence"]) == \
        (1, 0, 1, 2)
    # Same snapshot again in the same run: skipped.
    assert ltu.handle_poll(content, "t2", folder, keys, summary, ts, day)[0] is None
    # Restart, then the same snapshot is fetched again: written nowhere, not recounted.
    keys, summary = ltu.KeyState(ltu.load_keys(ltu.day_path(folder, day))), ltu.load_summary(folder, day)
    ltu.handle_poll(content, "t3", folder, keys, summary, None, day)
    assert ltu.load_summary(folder, day)["polls_counted"] == 1


def test_trip_update_recovery_failure_blocks_writes():
    """D12 fix 1: if the write and the key reload both fail, nothing is written until a reload works."""
    import tempfile
    from unittest import mock

    import log_trip_updates as ltu

    poll1 = ltu.parse(_trip_update_feed(1000), "t1")
    poll2 = ltu.parse(_trip_update_feed(1030), "t2")
    folder = Path(tempfile.mkdtemp(prefix="gt_recov_"))
    day = "20261121"
    path = ltu.day_path(folder, day)
    keys = ltu.KeyState(ltu.load_keys(path))
    # Rows reach the disk, the flush reports an error, and the recovery reload fails too.
    with mock.patch.object(ltu.os, "fsync", side_effect=OSError("io error")), \
            mock.patch.object(ltu, "load_keys", side_effect=OSError("read error")):
        try:
            ltu.append(poll1, folder, keys, day)
            raise AssertionError("expected the write to fail")
        except OSError:
            pass
    assert not keys.valid
    size = path.stat().st_size
    # While the file still cannot be read, the next poll writes nothing and raises.
    with mock.patch.object(ltu, "load_keys", side_effect=OSError("read error")):
        try:
            ltu.append(poll1, folder, keys, day)
            raise AssertionError("expected the reload to fail")
        except OSError:
            pass
    assert path.stat().st_size == size and not keys.valid
    # Once the reload works, the retry writes only what is missing: nothing for poll 1.
    assert ltu.append(poll1, folder, keys, day)[1] == 0 and keys.valid
    assert ltu.append(poll2, folder, keys, day)[1] == len(poll2)
    got = pd.read_csv(path, dtype=str)
    assert len(got) == len(poll1) + len(poll2) and not got.duplicated(list(ltu.KEY)).any()


def test_trip_update_summary_save_failure_then_replay():
    """D12 fix 2: a failed summary save leaves the summary unchanged; the replay counts once."""
    import tempfile
    from unittest import mock

    import log_trip_updates as ltu

    content = _trip_update_feed(1000)
    n_rows = len(ltu.parse(content, "t0"))
    folder = Path(tempfile.mkdtemp(prefix="gt_sumfail_"))
    day = "20261121"
    keys, summary = ltu.KeyState(valid=False), ltu.load_summary(folder, day)
    before = dict(summary)
    with mock.patch.object(ltu.os, "replace", side_effect=OSError("disk full")):
        try:
            ltu.handle_poll(content, "t1", folder, keys, summary, None, day)
            raise AssertionError("expected the summary save to fail")
        except OSError:
            pass
    assert summary == before                               # nothing adopted in memory
    # The main loop did not record the timestamp, so the same snapshot is handled again.
    line, ts = ltu.handle_poll(content, "t2", folder, keys, summary, None, day)
    assert line.split()[1] == "0" and ts == 1000           # rows already on disk
    s = ltu.load_summary(folder, day)
    assert (s["polls_counted"], s["rows_written"], s["last_feed_timestamp"]) == (1, n_rows, 1000)
    assert s["collisions"] == 2                            # diagnostics kept
    # Restart and replay again: still counted once.
    keys, summary = ltu.KeyState(valid=False), ltu.load_summary(folder, day)
    ltu.handle_poll(content, "t3", folder, keys, summary, None, day)
    assert ltu.load_summary(folder, day)["polls_counted"] == 1


def test_coverage_check():
    """FR04.2, D16: gaps, single odd days, missing logs, feed changes and period breaks."""
    import csv
    import tempfile
    from datetime import date, datetime, timedelta, timezone
    from zoneinfo import ZoneInfo

    import check_coverage as cc

    tz = ZoneInfo("America/Toronto")
    vf = ["polled_at", "feed_timestamp", "vehicle_id", "trip_id", "route_id", "lat", "lon",
          "bearing", "speed_mps", "stop_id", "current_status", "vehicle_timestamp"]

    def write_day(folder, d, routes, gap=None, skip=()):
        """Polls every 10 min from 05:00 to 23:50 local, minus an optional gap (local hours)."""
        t = datetime(d.year, d.month, d.day, 5, tzinfo=tz)
        polls = []
        while t.day == d.day:
            if not (gap and gap[0] <= t.hour + t.minute / 60 < gap[1]):
                polls.append(t.astimezone(timezone.utc).isoformat(timespec="seconds"))
            t += timedelta(minutes=10)
        if "vehicles" not in skip:
            with open(folder / f"vehicles_{d:%Y%m%d}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(vf)
                for p in polls:
                    for r in routes:
                        w.writerow([p, 1, f"bus_{r}", f"T{r}", r] + [""] * 7)
        if "trip_updates" not in skip:
            with open(folder / f"trip_updates_{d:%Y%m%d}.csv", "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["polled_at", "feed_timestamp", "trip_id"])
                for p in polls:
                    w.writerow([p, 1, "T"])

    def run(folder, start, end, feed_changes=()):
        days = [cc.scan_day(folder, d) for d in cc.weekdays(start, end)]
        return days, cc.assign_periods(days, set(feed_changes))

    full, reduced = ["1", "2", "3", "4"], ["1", "2"]
    # Case 1: 5 regular days (one 60 min gap), one odd day, 3 normal days, then 2 reduced days.
    folder = Path(tempfile.mkdtemp(prefix="gt_cov1_"))
    days = cc.weekdays(date(2027, 1, 4), date(2027, 1, 15))  # 10 weekdays
    sets = [full] * 5 + [reduced] + [full] * 2 + [reduced] * 2
    for i, (d, r) in enumerate(zip(days, sets)):
        write_day(folder, d, r + (["9"] if i in (6, 7) else []),  # "9" runs 2 days, no break
                  gap=(14, 14.75) if i == 2 else None)
    scanned, periods = run(folder, days[0], days[-1])
    assert scanned[2]["gaps"]["vehicles"] and scanned[2]["longest"]["vehicles"] == 60  # 13:50 to 14:50
    assert not scanned[1]["gaps"]["vehicles"] and scanned[1]["longest"]["vehicles"] == 10
    assert scanned[5]["change"] and scanned[5]["missing"] == ["3", "4"]   # single odd day
    assert [len(p) for p in periods] == [8, 2]             # break starts on the first changed day
    assert periods[1][0]["date"] == days[8]
    assert any("gap over 30 min" in line for line in cc.report(scanned, periods, 30))

    # Case 2: a missing log is not counted and does not interrupt a run of change days.
    folder = Path(tempfile.mkdtemp(prefix="gt_cov2_"))
    sets = [full] * 5 + [reduced] + [None] + [reduced] * 3
    for d, r in zip(days, sets):
        if r is None:
            write_day(folder, d, full, skip=("trip_updates",))
        else:
            write_day(folder, d, r)
    scanned, periods = run(folder, days[0], days[-1])
    assert not scanned[6]["present"] and scanned[6]["routes"] is None
    assert [len(p) for p in periods] == [5, 5] and periods[1][0]["date"] == days[5]
    counted = [sum(d["present"] for d in p) for p in periods]
    assert counted == [5, 4]

    # Case 3: an explicit feed change starts a new period; a new route running 5 days does too.
    folder = Path(tempfile.mkdtemp(prefix="gt_cov3_"))
    days = cc.weekdays(date(2027, 1, 4), date(2027, 1, 22))  # 15 weekdays
    for i, d in enumerate(days):
        write_day(folder, d, full + (["8"] if i >= 9 else []))
    _, periods = run(folder, days[0], days[-1], feed_changes=[days[3]])
    assert [p[0]["date"] for p in periods] == [days[0], days[3], days[9]]

    # Case 4 (Codex P2 diff review 1): a weekend feed change starts the period on Monday.
    _, periods = run(folder, days[0], days[-1], feed_changes=[date(2027, 1, 9)])  # Saturday
    assert periods[1][0]["date"] == date(2027, 1, 11)

    # Case 5 (Codex P2 diff review 1): a route absent on one baseline day stays regular; that
    # day is flagged and its return does not start a new period.
    folder = Path(tempfile.mkdtemp(prefix="gt_cov5_"))
    days = cc.weekdays(date(2027, 1, 4), date(2027, 1, 29))  # 20 weekdays
    for i, d in enumerate(days):
        write_day(folder, d, reduced if i == 2 else full)
    scanned, periods = run(folder, days[0], days[-1])
    assert len(periods) == 1 and len(periods[0]) == 20
    assert scanned[2]["change"] and scanned[2]["missing"] == ["3", "4"]
    assert periods[0][0]["regular"] == full

    # Case 6 (Codex P2 diff review 2): a route that starts on Wed Jan 6, inside the baseline,
    # and runs every day after it, ends the period on Jan 6, not after the baseline.
    folder = Path(tempfile.mkdtemp(prefix="gt_cov6_"))
    for i, d in enumerate(days):
        write_day(folder, d, full + (["7"] if d >= date(2027, 1, 6) else []))
    _, periods = run(folder, days[0], days[-1])
    assert [len(p) for p in periods] == [2, 18], [len(p) for p in periods]
    assert periods[1][0]["date"] == date(2027, 1, 6) and "7" in periods[1][0]["regular"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
