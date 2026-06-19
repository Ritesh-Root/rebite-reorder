# FlowPilot Reorder Backend

FastAPI service for the **frictionless meal reorder flow** (Cold to Closed '26).
It implements the exact API contract published in `../frontend/frontend-prompt.md`.

## Run

```bash
cd backend
pip install -r requirements.txt          # deps: fastapi, uvicorn, pytest, httpx
uvicorn app.main:app --reload --port 8000
```

- Base URL: `http://localhost:8000/api`
- Interactive docs: `http://localhost:8000/docs`
- Demo user header: `X-User-Id: u_demo` (defaults to `u_demo` if omitted)

## Test

```bash
cd backend
python -m pytest -q
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | liveness |
| GET | `/api/orders/history` | past orders, weekly "usuals" first |
| GET | `/api/orders/{order_id}` | single order detail |
| POST | `/api/reorder` | snapshot an order into a cart + detect edge cases |
| POST | `/api/reorder/resolve` | apply a fix, re-detect, return updated cart |
| POST | `/api/orders/place` | place the order (blocked if unresolved blockers) |
| POST | `/api/metrics/session` | capture taps/duration for the testing metrics |

## Edge cases detected (try reordering each seed order)

| Order | Triggers |
|---|---|
| `o_100` | clean happy path (no issues, ≤2 taps) |
| `o_101` | `PRICE_CHANGED` |
| `o_102` | `ITEM_UNAVAILABLE` + `PARTIAL_AVAILABILITY` (→ `MIN_ORDER_NOT_MET` if removed) |
| `o_103` | `RESTAURANT_CLOSED` (schedule for next slot) |
| `o_104` | `ADDRESS_UNSERVICEABLE` |
| `o_105` | `PAYMENT_EXPIRED` |
| `o_106` | `RESTAURANT_OFFLINE` (cannot reorder) |

## Architecture

- `app/models.py` — Pydantic DTOs (API boundary)
- `app/store.py` — in-memory domain model + seed data (no DB; demo)
- `app/orders.py` — history + detail services
- `app/reorder.py` — cart engine: build → compute/detect → resolve → place
- `app/main.py` — FastAPI routes + error mapping

## Security note (read before deploying)

Auth is a **demo shim**: the `X-User-Id` header is trusted with no token verification, and
CORS is fully open (`*`). That is fine for a local hackathon demo, but is not real
authentication — do not expose this publicly as-is. For production you would add real
auth (e.g., JWT/session), restrict CORS to known origins, and back the stores with a database.
