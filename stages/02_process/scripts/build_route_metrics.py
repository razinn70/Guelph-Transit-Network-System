"""Route level service metrics from a GTFS feed.

Usage (from the workspace root):
    python stages/02_process/scripts/build_route_metrics.py
    python stages/02_process/scripts/build_route_metrics.py --gtfs tests/fixtures/mini_gtfs
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "shared"))
from gtransit import stage_output  # noqa: E402
from gtransit.geo import project_lonlat, shape_lengths_km  # noqa: E402
from gtransit.gtfs import Feed, gtfs_time_to_seconds  # noqa: E402


def trip_lengths(feed: Feed) -> pd.DataFrame:
    """km per trip, from shapes when possible, otherwise stop to stop straight lines."""
    trips = feed.trips[["trip_id", "route_id", "service_id"] +
                       (["shape_id"] if "shape_id" in feed.trips else [])].copy()
    trips["km"] = np.nan
    trips["km_source"] = "stops"

    if feed.shapes is not None and "shape_id" in trips:
        lengths = shape_lengths_km(feed.shapes)
        trips["km"] = trips.shape_id.map(lengths)
        trips.loc[trips.km.notna(), "km_source"] = "shape"

    missing = trips.km.isna()
    if missing.any():
        st = feed.stop_times[feed.stop_times.trip_id.isin(trips.trip_id[missing])]
        st = st.merge(feed.stops[["stop_id", "stop_lat", "stop_lon"]], on="stop_id")
        st = st.sort_values(["trip_id", "stop_sequence"])
        x, y = project_lonlat(st.stop_lon.to_numpy(), st.stop_lat.to_numpy())
        st = st.assign(x=x, y=y)
        seg = np.hypot(st.groupby("trip_id").x.diff(), st.groupby("trip_id").y.diff())
        km = (st.assign(seg=seg).groupby("trip_id").seg.sum() / 1000)
        trips.loc[missing, "km"] = trips.loc[missing, "trip_id"].map(km)
    return trips


def trip_durations(feed: Feed) -> pd.DataFrame:
    """Minutes per trip, plus a flag for trips whose duration cannot be measured (D10).

    A trip with fewer than 2 stop times, or a first departure equal to (or after) its last
    arrival, has no usable duration. Its km still count, but it is left out of service hours
    and average speed.
    """
    st = feed.stop_times.copy()
    st["dep"] = st.departure_time.map(gtfs_time_to_seconds)
    st["arr"] = st.arrival_time.map(gtfs_time_to_seconds)
    g = st.groupby("trip_id")
    out = pd.DataFrame({
        "minutes": (g.arr.max() - g.dep.min()) / 60,
        "n_stop_times": g.size(),
    })
    out["invalid_duration"] = (out.n_stop_times < 2) | ~(out.minutes > 0)
    out.loc[out.invalid_duration, "minutes"] = np.nan
    return out.drop(columns="n_stop_times")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gtfs", default="stages/01_acquire/output/gtfs_latest.zip")
    ap.add_argument("--out", default=None, help="Output folder (default: stage 02 output)")
    args = ap.parse_args()

    feed = Feed.load(args.gtfs)
    out = Path(args.out) if args.out else stage_output("02")
    out.mkdir(parents=True, exist_ok=True)

    start, end = feed.date_range()
    window_days = (end - start).days + 1
    active = feed.active_dates()
    days_per_service = active.groupby("service_id").size().rename("days_in_window")

    # Weekday reference: the Wednesday in the window with the most service.
    active["weekday"] = pd.to_datetime(active.date).dt.day_of_week
    weds = active[active.weekday == 2]
    ref_day = weds.groupby("date").size().idxmax() if len(weds) else None
    ref_services = set(weds[weds.date == ref_day].service_id) if ref_day else set()

    trips = trip_lengths(feed)
    trips = trips.join(trip_durations(feed), on="trip_id")
    # A trip with no stop times at all is also invalid.
    trips["invalid_duration"] = trips.invalid_duration.fillna(True).astype(bool)
    trips = trips.join(days_per_service, on="service_id")
    trips["days_in_window"] = trips.days_in_window.fillna(0)
    trips["annual_runs"] = trips.days_in_window * 365 / window_days
    trips["annual_km"] = trips.km * trips.annual_runs
    trips["annual_hours"] = (trips.minutes / 60 * trips.annual_runs).fillna(0)
    # km of trips with a usable duration, so speed compares like with like (D10).
    trips["annual_km_timed"] = trips.annual_km.where(~trips.invalid_duration, 0)
    trips["runs_on_ref_weekday"] = trips.service_id.isin(ref_services)
    trips.to_csv(out / "trip_metrics.csv", index=False)

    name_cols = [c for c in ["route_short_name", "route_long_name"] if c in feed.routes]
    routes = (
        trips.groupby("route_id")
        .agg(
            weekday_trips=("runs_on_ref_weekday", "sum"),
            annual_trips=("annual_runs", "sum"),
            annual_revenue_km=("annual_km", "sum"),
            annual_service_hours=("annual_hours", "sum"),
            avg_trip_km=("km", "mean"),
            annual_km_timed=("annual_km_timed", "sum"),
            trips_using_stop_fallback=("km_source", lambda s: int((s == "stops").sum())),
            invalid_duration_trips=("invalid_duration", "sum"),
        )
        .reset_index()
        .merge(feed.routes[["route_id"] + name_cols], on="route_id", how="left")
    )
    # Blank (NaN) when a route has no trip with a usable duration.
    hours = routes.annual_service_hours.where(routes.annual_service_hours > 0)
    routes["avg_speed_kmh"] = routes.annual_km_timed / hours
    routes["invalid_duration_trips"] = routes.invalid_duration_trips.astype(int)
    routes = routes.drop(columns="annual_km_timed")
    routes = routes.sort_values("annual_revenue_km", ascending=False)
    routes = routes[["route_id"] + name_cols + [c for c in routes.columns
                                                if c not in ["route_id"] + name_cols]]
    routes.round(2).to_csv(out / "route_metrics.csv", index=False)

    summary = {
        "feed_window": [start.isoformat(), end.isoformat()],
        "window_days": window_days,
        "reference_weekday": str(ref_day),
        "routes": int(len(routes)),
        "annual_revenue_km": round(float(routes.annual_revenue_km.sum())),
        "annual_service_hours": round(float(routes.annual_service_hours.sum())),
        "trips_using_stop_fallback": int(routes.trips_using_stop_fallback.sum()),
        "invalid_duration_trips": int(routes.invalid_duration_trips.sum()),
        "caveats": [
            "Revenue km only; deadhead is not in GTFS.",
            "Annualized from one feed window; seasonal routes may be overstated.",
            "Trips with fewer than 2 stop times or zero duration count toward km but not "
            "toward service hours or average speed (invalid_duration_trips).",
        ],
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    print(f"Feed window {start} to {end} ({window_days} days)")
    print(f"{summary['routes']} routes, {summary['annual_revenue_km']:,} revenue km/year, "
          f"{summary['annual_service_hours']:,} service hours/year")
    print(routes.head(10).round(1).to_string(index=False))


if __name__ == "__main__":
    main()
