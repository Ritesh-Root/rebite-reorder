# Re:Bite — 2-Tap Reorder for Weekly Meals

A frictionless reorder flow for people who order the same meals every week.
**Reduce taps, preserve context, handle the messy edge cases — without dead ends.**

Built for the **Cold to Closed '26** hackathon.

🔗 **Live demo:** https://rebite-reorder-743502904048.asia-south1.run.app

| 10 → 2 | ~80% | 8/8 |
|:--:|:--:|:--:|
| taps to reorder | fewer taps vs a fresh order | edge cases handled |

---

## What it does
Reordering a usual meal drops from ~10 taps to **2**: tap your usual, tap place order.
Everything carries over automatically — items, customisations, delivery address, payment.
And when real life interferes, every problem has a one-tap fix instead of a dead end:

| Edge case | One-tap recovery |
|---|---|
| Item unavailable | Swap to substitute, or remove |
| Partial availability | Continue with the rest |
| Price changed | Acknowledge and continue |
| Restaurant closed | Schedule for next open slot |
| Restaurant offline | Routed to alternatives |
| Address unserviceable | Switch saved address |
| Payment expired | Switch saved payment |
| Below minimum | Add an item to cross it |

The cart **re-evaluates after every fix** — e.g. removing a sold-out item can drop you below the
minimum, which the flow then catches.

---

## Repository layout
```
backend/            FastAPI service (the reorder engine + edge-case detection)
  app/              models, store/seed, order + reorder services, API routes
  tests/            23 tests (happy path + every edge case + error paths)
frontend/usual-eats TanStack Start (React 19) app — the UI
  Dockerfile        container build used for the Cloud Run deploy
docs/               problem-framing, edge-cases, metrics (the case-study source)
submission/         screenshots, narrated demo video, PDF case study
plan.md             build plan + rubric mapping
INTEGRATION.md      how the frontend + backend wire together
```

> The frontend also lives as its own repo at **Ritesh-Root/usual-eats** (Lovable-connected) and
> is what's deployed at the live URL above.

---

## Run it locally

**Backend** (FastAPI, port 8000):
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000   # docs at /docs
python -m pytest -q                          # 23 tests
```

**Frontend** (TanStack Start, defaults to the backend on :8000, falls back to mock data):
```bash
cd frontend/usual-eats
bun install
bun run dev
```

See `INTEGRATION.md` for the full API contract and the edge-case → order mapping.

---

## How it's built
- **Backend:** Python / FastAPI. In-memory seed data engineered so each past order triggers a
  specific edge case. Cart state is immutable; issues are re-derived on every change.
- **Frontend:** React 19 + TanStack Start (SSR), Tailwind. Tap count + time are instrumented and
  posted to a metrics endpoint, so the headline numbers come from measurement, not guesswork.
- **Deploy:** containerised and served on Google Cloud Run.

## Verification
- Backend: **23/23 tests passing** (`cd backend && python -m pytest -q`).
- Integration verified by replaying the frontend's exact API payloads against the live backend.
- Frontend: type-checks clean and is deployed live (link above).
