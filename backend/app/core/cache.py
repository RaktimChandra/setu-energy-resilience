"""Read-through cache backed by Redis with a JSON-file snapshot fallback.

The snapshot fallback is the demo-day safety net: if a live source and Redis are
both unavailable, the last good payload persisted under data/cache/ is served.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Awaitable, Callable

DATA_DIR = Path(os.getenv("SETU_DATA_DIR", "/data"))
CACHE_DIR = DATA_DIR / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _snapshot_path(key: str) -> Path:
    safe = key.replace(":", "_").replace("/", "_")
    return CACHE_DIR / f"{safe}.snapshot.json"


async def cached(
    redis: Any,
    key: str,
    ttl: int,
    loader: Callable[[], Awaitable[Any]],
) -> Any:
    """Return cached value or call loader(); persist to Redis + disk snapshot."""
    # 1. Redis
    if redis is not None:
        try:
            raw = await redis.get(key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass

    # 2. Live loader
    try:
        value = await loader()
        payload = json.dumps({"data": value, "ts": time.time()})
        if redis is not None:
            try:
                await redis.set(key, json.dumps(value), ex=ttl)
            except Exception:
                pass
        _snapshot_path(key).write_text(payload)
        return value
    except Exception:
        # 3. Disk snapshot fallback (demo safety net)
        snap = _snapshot_path(key)
        if snap.exists():
            return json.loads(snap.read_text())["data"]
        raise
