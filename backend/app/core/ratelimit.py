"""Redis token-bucket rate limiter with graceful in-memory fallback.

Production feature: protects the API under heavy load and throttles a single
client. If Redis is unavailable, degrades to a per-process in-memory limiter so
the app never hard-fails during a demo.
"""
from __future__ import annotations

import time
from collections import defaultdict

from fastapi import HTTPException, Request, status

from app.config import get_settings

# In-memory fallback state: {key: (tokens, last_refill_ts)}
_local_buckets: dict[str, tuple[float, float]] = defaultdict(lambda: (0.0, 0.0))

# Lua script: atomic token-bucket refill + consume in Redis.
_LUA = """
local key = KEYS[1]
local rate = tonumber(ARGV[1])      -- tokens per second
local burst = tonumber(ARGV[2])     -- bucket capacity
local now = tonumber(ARGV[3])
local requested = tonumber(ARGV[4])

local data = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(data[1])
local ts = tonumber(data[2])
if tokens == nil then tokens = burst; ts = now end

local delta = math.max(0, now - ts)
tokens = math.min(burst, tokens + delta * rate)

local allowed = 0
if tokens >= requested then
    tokens = tokens - requested
    allowed = 1
end

redis.call('HMSET', key, 'tokens', tokens, 'ts', now)
redis.call('EXPIRE', key, 3600)
return {allowed, tokens}
"""


def _client_key(request: Request) -> str:
    api_key = request.headers.get("x-api-key")
    if api_key:
        return f"rl:key:{api_key}"
    client = request.client.host if request.client else "anon"
    return f"rl:ip:{client}"


def _local_allow(key: str, rate: float, burst: int) -> bool:
    tokens, ts = _local_buckets[key]
    now = time.time()
    if ts == 0.0:
        tokens, ts = float(burst), now
    tokens = min(burst, tokens + (now - ts) * rate)
    allowed = tokens >= 1
    if allowed:
        tokens -= 1
    _local_buckets[key] = (tokens, now)
    return allowed


async def rate_limit_dependency(request: Request) -> None:
    settings = get_settings()
    rate = settings.rate_limit_per_minute / 60.0
    burst = settings.rate_limit_burst
    key = _client_key(request)

    redis = getattr(request.app.state, "redis", None)
    allowed = True
    if redis is not None:
        try:
            res = await redis.eval(_LUA, 1, key, rate, burst, time.time(), 1)
            allowed = bool(res[0])
        except Exception:
            allowed = _local_allow(key, rate, burst)
    else:
        allowed = _local_allow(key, rate, burst)

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Slow down.",
            headers={"Retry-After": "1"},
        )
