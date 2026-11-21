"""Log Guelph Transit vehicle positions every N seconds into one CSV per day.

Leave this running for weeks (a spare laptop, a Raspberry Pi, or the SoCS Linux server with
`nohup`). Stage 05 uses the log to compare scheduled service with what actually happened.

Usage (from the workspace root):
    python stages/04_realtime/scripts/log_vehicles.py                 # forever, every 30 s
    python stages/04_realtime/scripts/log_vehicles.py --iterations 3  # quick test
    nohup python stages/04_realtime/scripts/log_vehicles.py > logger.out 2>&1 &
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402

URL = "https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice/vehicle/vehiclepositions.pb"
FIELDS = ["polled_at", "feed_timestamp", "vehicle_id", "trip_id", "route_id",
          "lat", "lon", "bearing", "speed_mps", "stop_id", "current_status", "vehicle_timestamp"]


def parse(content: bytes, polled_at: str) -> list[dict]:
    """Decode one VehiclePositions protobuf into flat rows."""
    from google.transit import gtfs_realtime_pb2

    msg = gtfs_realtime_pb2.FeedMessage()
    msg.ParseFromString(content)
    rows = []
    for e in msg.entity:
        if not e.HasField("vehicle"):
            continue
        v = e.vehicle
        rows.append({
            "polled_at": polled_at,
            "feed_timestamp": msg.header.timestamp,
            "vehicle_id": v.vehicle.id or e.id,
            "trip_id": v.trip.trip_id,
            "route_id": v.trip.route_id,
            "lat": v.position.latitude,
            "lon": v.position.longitude,
            "bearing": v.position.bearing if v.position.HasField("bearing") else "",
            "speed_mps": v.position.speed if v.position.HasField("speed") else "",
            "stop_id": v.stop_id,
            "current_status": v.current_status if v.HasField("current_status") else "",
            "vehicle_timestamp": v.timestamp,
        })
    return rows


def append(rows: list[dict], folder: Path) -> Path:
    path = folder / f"vehicles_{datetime.now().strftime('%Y%m%d')}.csv"
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
    return path


def main() -> None:
    import requests

    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=URL)
    ap.add_argument("--interval", type=int, default=30, help="seconds between polls")
    ap.add_argument("--iterations", type=int, default=0, help="0 means run forever")
    args = ap.parse_args()

    folder = stage_output("04", "logs")
    n, last_ts = 0, None
    while True:
        polled_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            r = requests.get(args.url, timeout=20)
            r.raise_for_status()
            rows = parse(r.content, polled_at)
            ts = rows[0]["feed_timestamp"] if rows else None
            if rows and ts != last_ts:  # skip duplicate snapshots
                path = append(rows, folder)
                print(f"{polled_at} {len(rows):3d} vehicles -> {path.name}", flush=True)
                last_ts = ts
        except Exception as e:  # keep logging through network blips
            print(f"{polled_at} error: {e}", flush=True)
        n += 1
        if args.iterations and n >= args.iterations:
            break
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
