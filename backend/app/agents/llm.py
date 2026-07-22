"""Async LLM client — provider-agnostic, currently Groq (OpenAI-compatible).

Groq is free, has generous rate limits, no credit card required, and serves
Llama 3.3 70B fast enough for real-time brief generation. Uses httpx (already
installed), so no new dependencies and no image rebuild required.

Every caller must handle `None` — if the key is missing or the call fails, the
brief still ships from the deterministic engines. LLM is enhancement, never a gate.
"""
from __future__ import annotations

import logging

import httpx

from app.config import get_settings

log = logging.getLogger("setu.llm")

_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
_DEFAULT_MODEL = "llama-3.3-70b-versatile"


async def complete(system: str, user: str, max_tokens: int = 500) -> str | None:
    s = get_settings()
    if not s.llm_api_key:
        return None
    model = s.llm_model or _DEFAULT_MODEL
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                _GROQ_URL,
                headers={
                    "Authorization": f"Bearer {s.llm_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "max_tokens": max_tokens,
                    "temperature": 0.4,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
        if r.status_code != 200:
            log.warning("LLM %s: %s", r.status_code, r.text[:200])
            return None
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:  # noqa: BLE001
        log.warning("LLM call failed: %s", e)
        return None
