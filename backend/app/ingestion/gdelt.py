"""GDELT 2.0 geopolitical event signals per corridor.

Uses the free GDELT DOC 2.0 API to measure, over the last 24h, how much negative
news coverage each chokepoint is attracting (volume + tone). These become the
'event_count' and 'event_tone' inputs to the corridor risk score.
"""
from __future__ import annotations

import httpx

_DOC = "https://api.gdeltproject.org/api/v2/doc/doc"

# Search phrases per corridor (kept specific to avoid noise).
_QUERIES = {
    "hormuz": '("Strait of Hormuz" OR "Persian Gulf" tanker) (oil OR crude OR shipping)',
    "bab_el_mandeb": '("Red Sea" OR "Bab-el-Mandeb" OR Houthi) (shipping OR tanker OR attack)',
    "malacca": '("Strait of Malacca") (oil OR tanker OR shipping)',
    "cape": '("Cape of Good Hope") (tanker OR shipping OR reroute)',
}


async def _fetch_corridor(client: httpx.AsyncClient, cid: str, query: str) -> dict:
    signal = {"event_count": 0, "event_tone": 0.0}
    # Volume (article count, 24h)
    try:
        r = await client.get(_DOC, params={
            "query": query, "mode": "artlist", "maxrecords": "75",
            "timespan": "24H", "format": "json", "sort": "hybridrel",
        })
        if r.status_code == 200 and r.text.strip().startswith("{"):
            arts = r.json().get("articles", [])
            signal["event_count"] = min(len(arts), 75) // 5  # scale to score units
    except Exception:
        pass
    # Tone timeline (average of latest points; negative = stress)
    try:
        r = await client.get(_DOC, params={
            "query": query, "mode": "timelinetone", "timespan": "24H", "format": "json",
        })
        if r.status_code == 200 and r.text.strip().startswith("{"):
            series = r.json().get("timeline", [])
            if series and series[0].get("data"):
                pts = [p.get("value", 0.0) for p in series[0]["data"][-6:]]
                if pts:
                    signal["event_tone"] = round(sum(pts) / len(pts), 2)
    except Exception:
        pass
    return signal


async def get_event_signals() -> dict[str, dict]:
    out: dict[str, dict] = {}
    async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "SETU/0.1"}) as client:
        for cid, query in _QUERIES.items():
            out[cid] = await _fetch_corridor(client, cid, query)
    return out
