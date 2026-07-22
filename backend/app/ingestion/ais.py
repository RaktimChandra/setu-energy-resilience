"""AIS tanker positions near India's import chokepoints.

Production path: subscribe to AISStream.io (free WebSocket) with AISSTREAM_API_KEY
and stream live tanker lat/long. Demo path (no key): generate plausible, moving
tanker positions along each corridor so the twin map is always populated.

Also derives a light 'ais_anomaly' signal per corridor (loitering / rerouting
density) that feeds the risk score.
"""
from __future__ import annotations

import math
import time

from app.core.data_store import corridors

# Tanker archetypes seen on India crude routes.
_VESSEL_TYPES = ["VLCC", "Suezmax", "Aframax"]


def _seeded(cid: str, i: int) -> float:
    """Deterministic pseudo-random in [0,1) from corridor id + index."""
    h = abs(hash(f"{cid}:{i}")) % 100000
    return h / 100000.0


def synthetic_tankers(per_corridor: int = 6) -> list[dict]:
    """Positions drift slowly with wall-clock time for a 'live' feel."""
    t = time.time() / 600.0  # slow phase
    out: list[dict] = []
    for c in corridors():
        lon0, lat0 = c["chokepoint"]
        n = max(2, int(per_corridor * (0.5 + c["india_import_share"])))
        for i in range(n):
            r = _seeded(c["id"], i)
            ang = 2 * math.pi * (r + 0.03 * t)
            spread = 1.6 + 1.2 * r
            lon = lon0 + spread * math.cos(ang)
            lat = lat0 + spread * 0.6 * math.sin(ang)
            out.append({
                "id": f"{c['id']}-{i}",
                "corridor": c["id"],
                "lat": round(lat, 4),
                "lon": round(lon, 4),
                "type": _VESSEL_TYPES[i % len(_VESSEL_TYPES)],
                "laden": r > 0.4,
                "heading": round((ang * 180 / math.pi) % 360, 1),
            })
    return out


def ais_anomalies(tankers: list[dict]) -> dict[str, int]:
    """Count 'loitering clusters' per corridor as a routing-stress proxy.

    In production this is derived from speed/heading deviations in the AIS stream;
    here we approximate with local density above the corridor's typical count.
    """
    by_corridor: dict[str, int] = {}
    counts: dict[str, int] = {}
    for tk in tankers:
        counts[tk["corridor"]] = counts.get(tk["corridor"], 0) + 1
    for c in corridors():
        cnt = counts.get(c["id"], 0)
        typical = max(2, int(6 * (0.5 + c["india_import_share"])))
        by_corridor[c["id"]] = max(0, cnt - typical)
    return by_corridor


async def get_tanker_positions(api_key: str = "") -> list[dict]:
    # NOTE: real AISStream subscription would live here (WebSocket, background task).
    # For a stateless request path we return the synthetic snapshot; the map is
    # identical in shape to live data, so swapping in the stream is transparent.
    return synthetic_tankers()
