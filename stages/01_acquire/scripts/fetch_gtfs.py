"""Download Guelph Transit's static GTFS feed, validate it, and write a manifest.

Usage (from the workspace root):
    python stages/01_acquire/scripts/fetch_gtfs.py
    python stages/01_acquire/scripts/fetch_gtfs.py --from-file path/to/google_transit.zip
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402
from gtransit.gtfs import Feed  # noqa: E402

GTFS_URL = "https://gismaps.guelph.ca/Pages/GTFS/google_transit.zip"


def download(url: str, dest: Path) -> None:
    import requests

    with requests.get(url, timeout=60, stream=True) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=GTFS_URL)
    ap.add_argument("--from-file", help="Use a zip you already downloaded instead of the URL")
    args = ap.parse_args()

    out = stage_output("01")
    raw = stage_output("01", "raw")
    stamp = datetime.now().strftime("%Y%m%d")
    dest = raw / f"gtfs_{stamp}.zip"

    if args.from_file:
        shutil.copyfile(args.from_file, dest)
        source = str(Path(args.from_file).resolve())
    else:
        print(f"Downloading {args.url}")
        download(args.url, dest)
        source = args.url

    feed = Feed.load(dest)  # raises if required files are missing
    start, end = feed.date_range()
    manifest = {
        "source": source,
        "downloaded_at": datetime.now().isoformat(timespec="seconds"),
        "file": dest.name,
        "bytes": dest.stat().st_size,
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "service_start": start.isoformat(),
        "service_end": end.isoformat(),
        "rows": {name: len(df) for name, df in feed.tables.items()},
        "has_shapes": feed.shapes is not None,
    }
    shutil.copyfile(dest, out / "gtfs_latest.zip")
    (out / "feed_manifest.json").write_text(json.dumps(manifest, indent=2))

    print(f"Saved {dest.name} ({manifest['bytes']:,} bytes)")
    print(f"Service period: {start} to {end}")
    print(f"Routes: {manifest['rows']['routes']}  Stops: {manifest['rows']['stops']}  "
          f"Trips: {manifest['rows']['trips']}")
    if end < datetime.now().date():
        print("WARNING: this feed has already expired. Check for a newer one.")
    if not manifest["has_shapes"]:
        print("WARNING: no shapes.txt, route km will fall back to stop to stop distances.")


if __name__ == "__main__":
    main()
