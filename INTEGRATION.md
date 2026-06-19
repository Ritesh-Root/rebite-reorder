# Running the full app (frontend + backend)

The frontend (`frontend/usual-eats`) talks to the backend (`backend/`) over the API contract.
The frontend defaults to `http://localhost:8000/api` (`VITE_API_BASE_URL` in `src/lib/api.ts`),
so just run the backend on port 8000 and the FE will use it automatically. If the backend is
unreachable, the FE silently falls back to its built-in mock data.

## 1. Start the backend (terminal 1)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## 2. Start the frontend (terminal 2)
```bash
cd frontend/usual-eats
bun install
bun run dev          # serves on http://localhost:8080 (or next free port)
```
Open the printed URL. The home screen loads "Your usuals" from the backend.

## Demoing the edge cases (with the backend live)
Edge cases are driven by **which order you reorder** (not the on-screen "🧪 Demo" picker —
that only simulates cases in offline/mock mode). Tap **Reorder** on:

| Order (restaurant) | Shows |
|---|---|
| Annapurna Tiffins (most recent usual) | **Happy path** — 2 taps to placed |
| Annapurna Tiffins (older usual, `o_101`) | `PRICE_CHANGED` |
| the `o_102` Annapurna order ("Order again") | `ITEM_UNAVAILABLE` → substitute / remove → `MIN_ORDER_NOT_MET` |
| Spice Route (`o_103`) | `RESTAURANT_CLOSED` → schedule |
| Green Bowl (`o_104`) | `ADDRESS_UNSERVICEABLE` → switch address |
| Tandoor House (`o_105`) | `PAYMENT_EXPIRED` → switch payment |
| Curry Corner (`o_106`) | `RESTAURANT_OFFLINE` (cannot reorder) |

## What the integration involved (backend adapted to the FE contract)
- `items_preview` returned as `[{name, emoji}]` (FE renders item thumbnails by name).
- Cart now returns `saved_addresses` / `saved_payments` so the FE picker sheets have options.
- Backend accepts the FE's action vocabulary (`substitute`, `remove`, `drop_unavailable`,
  `ack`, `schedule`, `change_address`, `change_payment`, `bump_qty`) in addition to the
  canonical names — added `DROP_UNAVAILABLE` and `BUMP_QTY` handlers.
- `OrderDetail` now extends `OrderSummary` to match the FE type.

## Verified
- Backend: 23/23 tests pass (`cd backend && python -m pytest -q`).
- Live replay of the FE's exact payloads succeeds for every scenario.
- Frontend: `bun install` + `tsc --noEmit` clean; `bun run dev` boots without errors.
