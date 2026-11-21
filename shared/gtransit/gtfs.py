"""Load a GTFS feed (zip or folder) into pandas and answer basic schedule questions."""
from __future__ import annotations

import io
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

REQUIRED = ["agency", "routes", "trips", "stops", "stop_times"]
OPTIONAL = ["calendar", "calendar_dates", "shapes", "feed_info"]

# Columns that must stay text even when they look like numbers (route "99" vs 99).
ID_COLS = {
    "route_id", "trip_id", "service_id", "shape_id", "stop_id",
    "agency_id", "block_id", "route_short_name", "parent_station",
}


class Feed:
    """A GTFS feed as a set of DataFrames: feed.routes, feed.trips, and so on."""

    def __init__(self, tables: dict[str, pd.DataFrame]):
        missing = [t for t in REQUIRED if t not in tables]
        if missing:
            raise ValueError(f"GTFS feed is missing required files: {missing}")
        if "calendar" not in tables and "calendar_dates" not in tables:
            raise ValueError("GTFS feed needs calendar.txt or calendar_dates.txt")
        self.tables = tables
        for name, df in tables.items():
            setattr(self, name, df)
        for name in OPTIONAL:
            if not hasattr(self, name):
                setattr(self, name, None)

    @classmethod
    def load(cls, path: str | Path) -> "Feed":
        path = Path(path)
        tables: dict[str, pd.DataFrame] = {}
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as z:
                for info in z.infolist():
                    name = Path(info.filename).stem
                    if info.filename.endswith(".txt") and name in REQUIRED + OPTIONAL:
                        tables[name] = _read(io.BytesIO(z.read(info)))
        else:
            for f in path.glob("*.txt"):
                if f.stem in REQUIRED + OPTIONAL:
                    tables[f.stem] = _read(f)
        return cls(tables)

    # ---------- service calendar ----------

    def date_range(self) -> tuple[date, date]:
        """First and last date the feed has any service."""
        days = []
        if self.calendar is not None and len(self.calendar):
            days += [_d(self.calendar.start_date.min()), _d(self.calendar.end_date.max())]
        if self.calendar_dates is not None and len(self.calendar_dates):
            added = self.calendar_dates[self.calendar_dates.exception_type == 1]
            if len(added):
                days += [_d(added.date.min()), _d(added.date.max())]
        return min(days), max(days)

    def active_dates(self) -> pd.DataFrame:
        """One row per (service_id, date) on which that service runs."""
        rows = []
        if self.calendar is not None:
            weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
            for r in self.calendar.itertuples(index=False):
                d, end = _d(r.start_date), _d(r.end_date)
                while d <= end:
                    if int(getattr(r, weekdays[d.weekday()])) == 1:
                        rows.append((r.service_id, d))
                    d += timedelta(days=1)
        active = pd.DataFrame(rows, columns=["service_id", "date"])
        if self.calendar_dates is not None and len(self.calendar_dates):
            cd = self.calendar_dates.assign(date=self.calendar_dates.date.map(_d))
            add = cd[cd.exception_type == 1][["service_id", "date"]]
            remove = cd[cd.exception_type == 2][["service_id", "date"]]
            active = pd.concat([active, add]).drop_duplicates()
            if len(remove):
                key = active.service_id + "|" + active.date.astype(str)
                rkey = set(remove.service_id + "|" + remove.date.astype(str))
                active = active[~key.isin(rkey)]
        return active.reset_index(drop=True)


def _read(src) -> pd.DataFrame:
    df = pd.read_csv(src, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip() for c in df.columns]
    for c in df.columns:
        if c in ID_COLS:
            continue
        converted = pd.to_numeric(df[c], errors="coerce")
        # Only convert a column when every non empty value is numeric.
        nonempty = df[c] != ""
        if nonempty.any() and converted[nonempty].notna().all():
            df[c] = converted
    return df


def _d(v) -> date:
    s = str(int(v)) if not isinstance(v, str) else v
    return date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def gtfs_time_to_seconds(t: str) -> float:
    """GTFS times can pass 24:00 (for example 25:10:00 is 1:10 am the next day)."""
    if not isinstance(t, str) or not t:
        return float("nan")
    h, m, s = t.strip().split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)
