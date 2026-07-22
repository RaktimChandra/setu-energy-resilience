"""Signal fusion — gathers every live source and merges them into the per-corridor
inputs the Risk Scoring agent consumes. Each source is cached and independently
fault-tolerant, so one API being down never breaks the fused picture.
"""
from __future__ import annotations

import asyncio

from app.core.cache import cached
from app.core.data_store import corridors
from app.ingestion.ais import ais_anomalies, get_tanker_positions
from app.ingestion.gdelt import get_event_signals
from app.ingestion.prices import brent_volatility, fetch_prices
from app.ingestion.sanctions import get_sanctions_signals

# Corridor sensitivity to the (global) Brent volatility signal.
_PRICE_BETA = {"hormuz": 1.0, "bab_el_mandeb": 0.6, "malacca": 0.3, "cape": 0.2}


async def _safe(coro, default):
    try:
        return await coro
    except Exception:
        return default


async def gather_signals(redis) -> dict:
    """Returns {'signals': {corridor_id: {...}}, 'tankers': [...], 'prices': [...], 'meta': {...}}."""
    prices, events, sanctions, tankers = await asyncio.gather(
        _safe(cached(redis, "prices:latest", 120, fetch_prices), []),
        _safe(cached(redis, "gdelt:latest", 900, get_event_signals), {}),
        _safe(cached(redis, "sanctions:latest", 86400, get_sanctions_signals), {}),
        _safe(cached(redis, "ais:latest", 60, lambda: get_tanker_positions()), []),
    )

    vol = brent_volatility(prices) if prices else 0.0
    anomalies = ais_anomalies(tankers) if tankers else {}

    fused: dict[str, dict] = {}
    for c in corridors():
        cid = c["id"]
        ev = events.get(cid, {}) if isinstance(events, dict) else {}
        sc = sanctions.get(cid, {}) if isinstance(sanctions, dict) else {}
        fused[cid] = {
            "price_vol_pct": round(vol * _PRICE_BETA.get(cid, 0.3), 2),
            "event_count": ev.get("event_count", 0),
            "event_tone": ev.get("event_tone", 0.0),
            "sanctions_flags": sc.get("sanctions_flags", 0),
            "ais_anomalies": anomalies.get(cid, 0),
        }

    meta = sanctions.get("_meta", {}) if isinstance(sanctions, dict) else {}
    return {"signals": fused, "tankers": tankers, "prices": prices, "meta": meta}
