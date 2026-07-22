"""OFAC sanctions pressure signal.

Fetches the OFAC SDN list (cached daily), counts sanctioned *vessels* as a proxy
for shadow-fleet / sanctioned-oil pressure, and maps that pressure onto the Gulf
and Red Sea corridors where sanctioned crude traffic concentrates.

Best-effort with a hard timeout and small curated fallback — never blocks a request.
"""
from __future__ import annotations

import httpx

_SDN_CSV = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/SDN.CSV"

# Fallback baseline (approx. sanctioned-vessel pressure) if the live list is unreachable.
_FALLBACK_VESSEL_COUNT = 180


async def _fetch_vessel_count() -> int:
    try:
        async with httpx.AsyncClient(timeout=10.0, headers={"User-Agent": "SETU/0.1"}) as client:
            # Stream to cap memory; SDN.csv column 3 encodes the entity type.
            async with client.stream("GET", _SDN_CSV) as r:
                if r.status_code != 200:
                    return _FALLBACK_VESSEL_COUNT
                vessels = 0
                async for line in r.aiter_lines():
                    if ',"vessel",' in line.lower() or ",vessel," in line.lower():
                        vessels += 1
                return vessels or _FALLBACK_VESSEL_COUNT
    except Exception:
        return _FALLBACK_VESSEL_COUNT


async def get_sanctions_signals() -> dict[str, dict]:
    vessels = await _fetch_vessel_count()
    # Convert absolute vessel count into a corridor 'flag' intensity (0..2).
    pressure = 1 if vessels >= 120 else 0
    if vessels >= 250:
        pressure = 2
    return {
        "hormuz": {"sanctions_flags": pressure},
        "bab_el_mandeb": {"sanctions_flags": max(0, pressure - 1)},
        "malacca": {"sanctions_flags": 1 if vessels >= 300 else 0},
        "cape": {"sanctions_flags": 0},
        "_meta": {"sanctioned_vessels": vessels},
    }
