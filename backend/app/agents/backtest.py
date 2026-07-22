"""Backtest replay — the lead-time proof.

Replays a historical daily signal series through the *live* risk scorer (not a
hardcoded curve) and reports the day SETU's corridor risk first crossed the alert
threshold versus the day the price shock actually hit. The gap between them is the
lead time — the metric that decides whether a system like this saves money.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

from app.agents.risk import score_corridor
from app.core.data_store import corridors

DATA_DIR = Path(os.getenv("SETU_DATA_DIR", "/data"))

_FILES = {"hormuz_2025": "backtest_hormuz_2025.json"}


@lru_cache
def _load(name: str) -> dict:
    fname = _FILES.get(name)
    if not fname:
        raise KeyError(name)
    path = DATA_DIR / fname
    if not path.exists():
        alt = Path(__file__).resolve().parents[2] / "data" / fname
        path = alt if alt.exists() else path
    return json.loads(path.read_text(encoding="utf-8"))


def _corridor(cid: str) -> dict:
    for c in corridors():
        if c["id"] == cid:
            return c
    raise KeyError(cid)


def run(name: str = "hormuz_2025") -> dict:
    ds = _load(name)
    corridor = _corridor(ds["corridor"])
    threshold = ds.get("alert_threshold", 60)

    points = []
    alert_idx = None
    shock_idx = None
    for i, day in enumerate(ds["series"]):
        signals = {
            "price_vol_pct": day["price_vol_pct"],
            "event_tone": day["event_tone"],
            "event_count": day["event_count"],
            "sanctions_flags": day["sanctions_flags"],
            "ais_anomalies": day["ais_anomalies"],
        }
        r = score_corridor(corridor, signals)
        if alert_idx is None and r.score >= threshold:
            alert_idx = i
        if day.get("is_shock") and shock_idx is None:
            shock_idx = i
        points.append({
            "date": day["date"], "brent": day["brent"], "score": r.score,
            "level": r.level, "is_shock": day.get("is_shock", False),
            "crossed": r.score >= threshold,
        })

    lead_days = None
    if alert_idx is not None and shock_idx is not None:
        lead_days = max(0, shock_idx - alert_idx)

    return {
        "id": ds["id"],
        "title": ds["title"],
        "threshold": threshold,
        "series": points,
        "alert_date": points[alert_idx]["date"] if alert_idx is not None else None,
        "shock_date": points[shock_idx]["date"] if shock_idx is not None else None,
        "lead_days": lead_days,
        "headline": (
            f"SETU crossed its alert threshold on {points[alert_idx]['date']} — "
            f"{lead_days} day(s) before the Brent shock on {points[shock_idx]['date']}."
            if lead_days is not None else "No threshold crossing detected."
        ),
        "source_note": ds.get("source_note", ""),
    }
