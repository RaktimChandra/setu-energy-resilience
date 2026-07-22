"""Loads curated static datasets (corridors, refineries, crude grades, baselines).

These are the deterministic backbone of the digital twin. Live signals modulate
them; they never disappear, which is what keeps the demo robust.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(os.getenv("SETU_DATA_DIR", "/data"))


def _load(name: str) -> dict | list:
    path = DATA_DIR / name
    if not path.exists():
        # Fallback for local (non-Docker) runs: repo-relative data dir.
        alt = Path(__file__).resolve().parents[3] / "data" / name
        path = alt if alt.exists() else path
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache
def corridors() -> list[dict]:
    return _load("corridors.json")


@lru_cache
def refineries() -> list[dict]:
    return _load("refineries.json")


@lru_cache
def crude_grades() -> dict:
    return _load("crude_grades.json")


@lru_cache
def baselines() -> dict:
    return _load("baselines.json")
