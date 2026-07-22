"""SETU API gateway — FastAPI app with lifespan, CORS, rate limiting, health."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import router
from app.api.ws import ws_router
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("setu")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.redis = None
    try:
        import redis.asyncio as aioredis

        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        await client.ping()
        app.state.redis = client
        log.info("redis connected")
    except Exception as e:  # noqa: BLE001
        log.warning("redis unavailable, running degraded (in-memory) mode: %s", e)
    yield
    if getattr(app.state, "redis", None) is not None:
        await app.state.redis.aclose()


app = FastAPI(
    title="SETU — Strategic Energy Threat & Resilience Unit",
    description="Live energy-import supply-chain resilience command API.",
    version=__version__,
    lifespan=lifespan,
)

_settings = get_settings()

# Default so routes work even if lifespan hasn't run (e.g. under TestClient).
app.state.redis = None

app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(ws_router)


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {
        "status": "ok",
        "service": "setu",
        "version": __version__,
        "demo_mode": _settings.setu_demo_mode,
        "redis": getattr(app.state, "redis", None) is not None,
        "llm": _settings.has_llm,
    }


@app.get("/", tags=["system"])
async def root() -> dict:
    return {"service": "SETU", "docs": "/docs", "health": "/health"}
