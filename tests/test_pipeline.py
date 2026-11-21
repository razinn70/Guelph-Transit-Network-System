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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
