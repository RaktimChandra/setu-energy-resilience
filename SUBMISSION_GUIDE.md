# SETU — Submission Guide (ET AI Hackathon 2.0, Phase 2)

Everything is built. This guide takes you from "code on disk" to "submitted on Unstop."

---

## 1. What's built & where

```
setu/
  backend/        FastAPI · agents · ingestion · rate limiting · tests
  frontend/       React command center · deck.gl twin · backtest · ledger
  data/           corridors, refineries, crude grades, baselines, backtest series
  docs/           architecture.svg / .png · SETU_Detailed_Document.pdf  ← submission PDF
  deck/           SETU_Pitch_Deck.pptx                                   ← the deck
  demo/           demo_reel.html                                         ← auto-play sizzle
  docker-compose.yml · README.md · .env
```

Backend is tested (8/8 passing: `cd backend && pytest -q`).

---

## 2. Run it

```bash
cd "C:\ET AI Hackathon 2.0\setu"
docker compose up --build       # UI http://localhost:5173 · API http://localhost:8000/docs
```
First build pulls Postgres/Redis and installs deps (a few minutes). Or run pieces manually per `README.md`.

---

## 3. Go fully live (optional but recommended for the recording)

Get free keys (5 min) and paste into `.env`, then restart:
- **AISStream** — https://aisstream.io  → `AISSTREAM_API_KEY=`
- **EIA** — https://www.eia.gov/opendata/register.php  → `EIA_API_KEY=`
- **NewsAPI** — https://newsapi.org/register  → `NEWSAPI_KEY=`

Without keys the app runs in demo mode (still fully functional).

---

## 4. Record the 3–4 min demo video

**Structure:** ~40s auto-reel intro + ~2.5–3 min live walkthrough.

**Part A — intro:** open `demo/demo_reel.html` in Chrome, press **F11**, screen-record one loop (~40s).

**Part B — live walkthrough script** (record the running app at http://localhost:5173):
1. *(0:00)* "This is SETU — India's energy-import resilience command center." Pan the live map: tankers, corridor risk rail, price ticker.
2. *(0:30)* Point to a corridor card. "Risk is fused from AIS, GDELT events, sanctions and prices — every point is explainable."
3. *(1:00)* Drag the scenario sliders → click **Hormuz closure**. "Watch the cascade: SPR falls, diesel exposure rises, GDP impact — in seconds, with explicit assumptions."
4. *(1:40)* Point to the procurement panel. "It doesn't just alert — it ranks executable alternatives, routing away from the stressed corridor." Click **Brief** → the PDF opens.
5. *(2:20)* Open **Backtest — 2025 Hormuz shock**. "Replayed against the June 2025 standoff, SETU flagged it four days before the price shock."
6. *(2:50)* Open **Decision Ledger**. "Every decision is hash-chained and tamper-evident." Close on the architecture line.

**Export:** 1080p, compress with HandBrake to **≤ 50 MB** (mp4). If it exceeds 50 MB, upload to Google Drive and use the optional Drive-link field.

---

## 5. Push to GitHub

```bash
cd "C:\ET AI Hackathon 2.0\setu"
git init
git add .
git commit -m "SETU — energy supply-chain resilience command center"
# create an empty public repo on github.com first, then:
git remote add origin https://github.com/<you>/setu.git
git branch -M main
git push -u origin main
```
`.gitignore` already excludes `.env`, `node_modules`, caches. (I can drive this for you via the Chrome connection if you'd like.)

---

## 6. Submit on Unstop (Phase 2 form)

| Field | What to upload |
|---|---|
| Detailed document (PDF, required) | `docs/SETU_Detailed_Document.pdf` |
| Additional file (optional) | `deck/SETU_Pitch_Deck.pptx` |
| Problem statement | **PS 2 — AI-Driven Energy Supply Chain Resilience** |
| GitHub URL (required) | your repo link |
| Video Drive link (optional) | only if video > 50 MB |
| Demo video (mp4/mkv, ≤50 MB) | your recording |

Deadline: **22 July 2026, 23:59 IST**. (I can drive the Unstop form via the Chrome connection when you're ready.)

---

## 7. Final checklist
- [ ] App runs (`docker compose up`)
- [ ] `.env` keys added (optional)
- [ ] Demo video recorded + compressed ≤50 MB
- [ ] GitHub repo public + pushed
- [ ] PDF + deck ready in `docs/` and `deck/`
- [ ] Unstop form completed + submitted before deadline
