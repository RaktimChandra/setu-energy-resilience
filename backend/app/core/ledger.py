"""Hash-chained, tamper-evident decision ledger.

Every material action SETU surfaces — a critical risk alert, a scenario run, a
procurement recommendation — is appended as a block whose hash includes the
previous block's hash. Any retroactive edit breaks the chain, giving a
cryptographically verifiable audit trail for national-security decisions.

Not a distributed blockchain (no consensus needed for a single authority system),
but the same integrity guarantee: append-only, verifiable provenance.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

_LEDGER_PATH = Path(os.getenv("SETU_DATA_DIR", "/data")) / "cache" / "ledger.jsonl"
_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)

GENESIS = "0" * 64


def _hash(block: dict) -> str:
    payload = json.dumps(block, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def _last_hash() -> str:
    if not _LEDGER_PATH.exists():
        return GENESIS
    last = GENESIS
    with _LEDGER_PATH.open() as f:
        for line in f:
            line = line.strip()
            if line:
                last = json.loads(line)["hash"]
    return last


def append(event_type: str, summary: str, payload: dict) -> dict:
    prev = _last_hash()
    body = {
        "ts": round(time.time(), 3),
        "type": event_type,
        "summary": summary,
        "payload": payload,
        "prev": prev,
    }
    block = {**body, "hash": _hash(body)}
    try:
        with _LEDGER_PATH.open("a") as f:
            f.write(json.dumps(block) + "\n")
    except OSError:
        # Ledger write must never block a decision path (e.g. read-only mount).
        pass
    return block


def read_all() -> list[dict]:
    if not _LEDGER_PATH.exists():
        return []
    out = []
    with _LEDGER_PATH.open() as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def verify() -> dict:
    """Recompute the chain and confirm no block was tampered with."""
    prev = GENESIS
    count = 0
    for block in read_all():
        body = {k: block[k] for k in ("ts", "type", "summary", "payload", "prev")}
        if block["prev"] != prev or _hash(body) != block["hash"]:
            return {"valid": False, "broken_at": count, "blocks": count}
        prev = block["hash"]
        count += 1
    return {"valid": True, "blocks": count, "head": prev}
