"""Geometry helpers. All length math happens in EPSG:26917 (metres), never in degrees."""
from __future__ import annotations

import pandas as pd
from pyproj import Transformer
from shapely.geometry import LineString

PROJECTED_CRS = "EPSG:26917"  # NAD83 / UTM zone 17N, covers Guelph
_to_utm = Transformer.from_crs("EPSG:4326", PROJECTED_CRS, always_xy=True)


def project_lonlat(lon, lat):
    """Longitude and latitude (degrees) to UTM metres."""
    return _to_utm.transform(lon, lat)


def shapes_to_lines(shapes: pd.DataFrame) -> dict[str, LineString]:
    """GTFS shapes.txt to {shape_id: LineString in metres}."""
    lines = {}
    for shape_id, g in shapes.sort_values(["shape_id", "shape_pt_sequence"]).groupby("shape_id"):
        x, y = project_lonlat(g.shape_pt_lon.to_numpy(), g.shape_pt_lat.to_numpy())
        if len(g) >= 2:
            lines[shape_id] = LineString(zip(x, y))
    return lines


def shape_lengths_km(shapes: pd.DataFrame) -> pd.Series:
    """Length of every shape in km, measured on the projected line."""
    return pd.Series({sid: line.length / 1000 for sid, line in shapes_to_lines(shapes).items()},
                     name="shape_km")
