"""Background ingestion worker — polls live sources on an interval and refreshes
Redis + disk snapshots. Runs as its own container (see docker-compose 'worker').
"""
from __future__ import annotations

import asyncio
import json
import logging

import redis.asyncio as aioredis

from app.config import get_settings
from app.core.cache import _snapshot_path
from app.ingestion.gdelt import get_event_signals
from app.ingestion.prices import fetch_prices
from app.ingestion.sanctions import get_sanctions_signals

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("setu.ingest")

POLL_SECONDS = 60


async def _one(redis, key: str, ttl: int, loader) -> None:
    try:
        data = await loader()
        _snapshot_path(key).write_text(json.dumps({"data": data}))
        if redis is not None:
            await redis.set(key, json.dumps(data), ex=ttl)
        log.info("refreshed %s", key)
    except Exception as e:  # noqa: BLE001
        log.warning("%s refresh failed (keeping snapshot): %s", key, e)


async def _refresh(redis) -> None:
    await _one(redis, "prices:latest", 120, fetch_prices)
    await _one(redis, "gdelt:latest", 900, get_event_signals)
    await _one(redis, "sanctions:latest", 86400, get_sanctions_signals)


async def main() -> None:
    settings = get_settings()
    redis = None
    try:
        redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        await redis.ping()
        log.info("connected to redis")
    except Exception as e:  # noqa: BLE001
        log.warning("redis unavailable, snapshot-only mode: %s", e)
        redis = None

    while True:
        await _refresh(redis)
        await asyncio.sleep(POLL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
