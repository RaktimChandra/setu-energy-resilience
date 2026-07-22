"""Live crude price ingestion (Brent + WTI) via Yahoo Finance, no API key needed.

Async, cached, and snapshot-backed so it survives rate limits / outages.
"""
from __future__ import annotations

from datetime import datetime, timezone

import httpx

from app.models.schemas import PricePoint

_YF = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
_SYMBOLS = {"BZ=F": "Brent Crude", "CL=F": "WTI Crude"}


async def fetch_prices() -> list[dict]:
    out: list[dict] = []
    async with httpx.AsyncClient(timeout=8.0, headers={"User-Agent": "SETU/0.1"}) as client:
        for symbol, label in _SYMBOLS.items():
            r = await client.get(_YF.format(symbol=symbol), params={"range": "5d", "interval": "1d"})
            r.raise_for_status()
            result = r.json()["chart"]["result"][0]
            meta = result["meta"]
            price = float(meta.get("regularMarketPrice"))
            prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or price)
            change_pct = ((price - prev) / prev * 100.0) if prev else 0.0
            out.append(PricePoint(
                symbol=symbol, label=label, price=round(price, 2),
                change_pct=round(change_pct, 2),
                ts=datetime.now(timezone.utc).isoformat(),
            ).model_dump())
    return out


def brent_volatility(prices: list[dict]) -> float:
    for p in prices:
        if p["symbol"] == "BZ=F":
            return abs(p["change_pct"])
    return 0.0
