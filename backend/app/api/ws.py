"""WebSocket live push — streams the fused twin state (corridor risk, prices,
tankers) to every connected client on an interval. This is what makes the command
center feel alive without the UI polling.
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.agents import risk, signals

log = logging.getLogger("setu.ws")
ws_router = APIRouter()

PUSH_INTERVAL = 5.0


@ws_router.websocket("/ws/twin")
async def twin_stream(websocket: WebSocket):
    await websocket.accept()
    redis = getattr(websocket.app.state, "redis", None)
    try:
        while True:
            fused = await signals.gather_signals(redis)
            ranked = risk.score_all(fused["signals"])
            await websocket.send_json({
                "type": "twin",
                "corridors": [r.model_dump() for r in ranked],
                "prices": fused["prices"],
                "tankers": fused["tankers"],
                "meta": fused["meta"],
            })
            await asyncio.sleep(PUSH_INTERVAL)
    except WebSocketDisconnect:
        log.info("twin client disconnected")
    except Exception as e:  # noqa: BLE001
        log.warning("twin stream error: %s", e)
        try:
            await websocket.close()
        except Exception:
            pass
