"""Pull one snapshot of each Guelph Transit realtime feed and save it as readable JSON.

Usage: python stages/01_acquire/scripts/snapshot_realtime.py
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402

BASE = "https://glphprdtmgtfs.glphtrpcloud.com/tmgtfsrealtimewebservice"
FEEDS = {
    "vehicles": f"{BASE}/vehicle/vehiclepositions.pb",
    "trip_updates": f"{BASE}/tripupdate/tripupdates.pb",
    "alerts": f"{BASE}/alert/alerts.pb",
}


def fetch(url: str):
    import requests
    from google.protobuf.json_format import MessageToDict
    from google.transit import gtfs_realtime_pb2

    r = requests.get(url, timeout=30)
    r.raise_for_status()
    msg = gtfs_realtime_pb2.FeedMessage()
    msg.ParseFromString(r.content)
    return MessageToDict(msg)


def main() -> None:
    out = stage_output("01")
    stamp = datetime.now().strftime("%Y%m%dT%H%M")
    for name, url in FEEDS.items():
        try:
            data = fetch(url)
            n = len(data.get("entity", []))
            (out / f"realtime_snapshot_{name}_{stamp}.json").write_text(json.dumps(data, indent=1))
            print(f"{name:13s} OK   {n} entities")
        except Exception as e:  # report every feed, do not stop at the first failure
            print(f"{name:13s} FAIL {e}")
            print("              Check the current URL in _config/data_sources.md notes.")


if __name__ == "__main__":
    main()
