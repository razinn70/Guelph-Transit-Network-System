"""Workspace paths, so every script finds stage folders the same way."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

STAGES = {
    "01": "01_acquire",
    "02": "02_process",
    "03": "03_spatial",
    "04": "04_realtime",
    "05": "05_optimize",
    "06": "06_impact",
    "07": "07_map",
    "08": "08_outreach",
}


def stage_dir(num: str) -> Path:
    return ROOT / "stages" / STAGES[num]


def stage_output(num: str, *parts: str) -> Path:
    path = stage_dir(num) / "output"
    for p in parts:
        path = path / p
    path.mkdir(parents=True, exist_ok=True)
    return path
