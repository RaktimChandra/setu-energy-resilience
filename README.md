# SETU — Strategic Energy Threat & Resilience Unit

> India's live command center for energy-import supply-chain resilience.
> Watches every tanker, price tick, and geopolitical signal across India's crude-import corridors,
> scores disruption risk in real time, simulates named shock scenarios, and generates
> **executable** rerouting + strategic-reserve plans — turning a reactive crisis desk into an
> anticipatory control system.

Built for **ET AI Hackathon 2.0 · Problem Statement 2 (Energy Supply Chain Resilience)**.

---

## Why it matters
India imports ~88% of its crude; ~40% transits the Strait of Hormuz. Strategic reserves cover
only ~9.5 days. Today that exposure is managed reactively. SETU makes it anticipatory:
**signal → risk score → scenario → executable plan → ministerial brief**, in seconds.

---

## Architecture (distributed, production-shaped)

```
Frontend (React/Vite/TS, MapLibre+deck.gl, Framer Motion, WebSocket)
   │  REST + WS
API Gateway (FastAPI · JWT · CORS · Redis token-bucket rate limiting · caching)
   │
Agent Orchestrator (supervisor) ── Risk Scoring · Scenario Simulator · Procurement Orchestrator · SPR Optimizer · Reporting
   │
Message bus (Redis Streams) + workers ── AIS · Prices · GDELT/News · Sanctions ingestion
   │
Data layer: PostgreSQL+PostGIS · TimescaleDB · pgvector (RAG) · Redis (cache/rate-limit/stream)
```

See [`../SETU_Master_Blueprint.md`](../SETU_Master_Blueprint.md) for the full strategy + build plan.

---

## Quick start

```bash
cp .env.example .env          # add API keys (optional; app runs in demo mode without them)
docker compose up --build     # brings up api, db, redis
# API:      http://localhost:8000  (docs at /docs, health at /health)
# Frontend: http://localhost:5173
```

Run the backend alone (no Docker):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run the frontend alone:

```bash
cd frontend
npm install
npm run dev
```

---

## Data sources (real, free)
| Signal | Source |
|---|---|
| Tanker positions (AIS) | AISStream.io (free WebSocket) |
| Crude prices (Brent/WTI) | Yahoo Finance / EIA |
| Geopolitical events | GDELT 2.0 |
| Sanctions | OFAC SDN list |
| Ports / chokepoints / refineries | Curated GeoJSON (`data/`) |

The app **degrades gracefully**: if a live API is unavailable, cached snapshots in `data/` keep every screen working — the demo never breaks.

---

## Status
Scaffold + foundation. Build plan is day-by-day through 22 Jul 2026 (see blueprint §15).

## License
MIT
