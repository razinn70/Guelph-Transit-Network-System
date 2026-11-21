"""Who and what each route covers: length, stops, 400 m walking catchment, ward overlap.

Usage (from the workspace root):
    python stages/03_spatial/scripts/route_coverage.py
    python stages/03_spatial/scripts/route_coverage.py --wards stages/03_spatial/references/wards.geojson

Ward overlap runs only if you pass a wards GeoJSON (download it from explore.guelph.ca).
Census population per catchment is the next step (needs the 2021 DA boundary file).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import shapely
from shapely.geometry import Point, shape
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402
from gtransit.geo import _to_utm, project_lonlat  # noqa: E402
from gtransit.gtfs import Feed  # noqa: E402

WALK_M = 400  # common transit planning walk distance to a local bus stop


def load_wards(path: Path) -> dict:
    gj = json.loads(path.read_text())
    wards = {}
    for i, f in enumerate(gj["features"]):
        props = f.get("properties", {})
        name = next((str(props[k]) for k in props if "ward" in k.lower()), f"ward_{i}")
        wards[name] = shapely.transform(shape(f["geometry"]), _to_utm.transform, interleaved=False)
    return wards


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gtfs", default="stages/01_acquire/output/gtfs_latest.zip")
    ap.add_argument("--wards", default=None)
    args = ap.parse_args()

    feed = Feed.load(args.gtfs)
    out = stage_output("03")
    stops = feed.stops.copy()
    stops["x"], stops["y"] = project_lonlat(stops.stop_lon.to_numpy(), stops.stop_lat.to_numpy())
    pts = {r.stop_id: Point(r.x, r.y) for r in stops.itertuples()}

    route_stops = (feed.stop_times[["trip_id", "stop_id"]]
                   .merge(feed.trips[["trip_id", "route_id"]], on="trip_id")
                   .drop_duplicates(["route_id", "stop_id"]))
    wards = load_wards(Path(args.wards)) if args.wards else {}

    rows, catchments = [], {}
    for route_id, g in route_stops.groupby("route_id"):
        area = unary_union([pts[s].buffer(WALK_M) for s in g.stop_id if s in pts])
        catchments[route_id] = area
        row = {"route_id": route_id, "stops": len(g), "catchment_km2": area.area / 1e6}
        for w, poly in wards.items():
            row[f"share_in_{w}"] = area.intersection(poly).area / area.area
        rows.append(row)

    df = pd.DataFrame(rows)
    # How much of each route's catchment no other route covers (high = route is essential).
    for r in df.itertuples():
        others = unary_union([a for k, a in catchments.items() if k != r.route_id])
        own = catchments[r.route_id]
        df.loc[r.Index, "unique_share"] = own.difference(others).area / own.area if own.area else 0
    df.round(3).to_csv(out / "route_coverage.csv", index=False)
    print(df.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
