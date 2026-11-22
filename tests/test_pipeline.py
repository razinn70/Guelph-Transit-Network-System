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

    from log_trip_updates import FIELDS, append, day_path, key_of, load_keys, parse

    folder = Path(tempfile.mkdtemp(prefix="gt_tu_"))
    day = "20261121"
    path = day_path(folder, day)
    poll1 = parse(_trip_update_feed(1000), "t1")
    poll2 = parse(_trip_update_feed(1030), "t2")

    keys = load_keys(path)
    append(poll1, folder, keys, day)
    append(poll1, folder, keys, day)                       # same poll twice in one run
    keys = load_keys(path)                                 # clean restart
    append(poll1, folder, keys, day)
    # Crash part way through a row of poll 2: the key columns are on disk, the rest is not.
    with open(path, "a", newline="") as f:
        f.write("t2,1030,A,A,trip,0,,99,,,bus_1,,last_passed,2,S")
    keys = load_keys(path)                                 # restart repairs the tail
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
    keys = ltu.load_keys(ltu.day_path(folder, "20261121"))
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
    keys = ltu.load_keys(ltu.day_path(folder, "20261121"))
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
    keys, summary = ltu.load_keys(ltu.day_path(folder, day)), ltu.load_summary(folder, day)
    line, ts = ltu.handle_poll(content, "t1", folder, keys, summary, None, day)
    assert line is not None and "1 collisions" in line and ts == 2000
    s = ltu.load_summary(folder, day)
    assert (s["polls_counted"], s["rows_written"], s["collisions"], s["no_stop_sequence"]) == \
        (1, 0, 1, 2)
    # Same snapshot again in the same run: skipped.
    assert ltu.handle_poll(content, "t2", folder, keys, summary, ts, day)[0] is None
    # Restart, then the same snapshot is fetched again: written nowhere, not recounted.
    keys, summary = ltu.load_keys(ltu.day_path(folder, day)), ltu.load_summary(folder, day)
    ltu.handle_poll(content, "t3", folder, keys, summary, None, day)
    assert ltu.load_summary(folder, day)["polls_counted"] == 1


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
