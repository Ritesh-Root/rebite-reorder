# Cold to Closed '26 — Meal Reorder Flow

**Challenge:** Create a frictionless reorder flow for users who order the same meals weekly.
**Principles:** Reduce taps · preserve context · handle edge cases.
**Context:** India food-delivery / tiffin app (Swiggy/Zomato-style).
**Deadline:** 25 Jun 2026, 05:31 AM IST.

> Note: an earlier B2B-sales version of this brief was scoped by mistake; that work is parked in
> `_archive-sales-brief/`. This plan is the active one.

---

## Division of labour
| Owner | Scope |
|---|---|
| **You ("frontend")** | Build the UI from `frontend/frontend-prompt.md`; **own all aesthetics**; run the quick usability test that produces the tap-count metrics. |
| **Me ("backend")** | FastAPI service implementing the reorder API contract: order history/"usuals", one-tap reorder with context preservation, edge-case detection + resolution, order placement, metrics capture. Plus the supporting docs. |

---

## Deliverables → evaluation criteria
| Criterion | Deliverable | Owner | Status |
|---|---|---|---|
| Clear problem framing with user evidence | `docs/problem-framing.md` (personas + insights) | me (draft) | [ ] |
| Measurable outcome metrics from testing | metrics endpoint + `docs/metrics.md` (before/after taps) | me + you (test) | [ ] |
| Edge case documentation | `docs/edge-cases.md` | me | [ ] |
| Figma prototype **or** working demo | working demo = your UI + my backend | both | [ ] |

---

## API contract (single source of truth)
Defined in `frontend/frontend-prompt.md` and implemented by `backend/`. Endpoints:
```
GET  /api/orders/history
GET  /api/orders/{order_id}
POST /api/reorder                 -> rebuilt cart + edge-case issues[]
POST /api/reorder/resolve         -> updated cart after a fix
POST /api/orders/place
POST /api/metrics/session
```
Demo auth via `X-User-Id: u_demo`. JSON throughout.

## Edge cases the backend detects (criterion: edge case documentation)
`ITEM_UNAVAILABLE` · `PARTIAL_AVAILABILITY` · `PRICE_CHANGED` · `RESTAURANT_CLOSED` ·
`RESTAURANT_OFFLINE` · `ADDRESS_UNSERVICEABLE` · `PAYMENT_EXPIRED` · `MIN_ORDER_NOT_MET`

## Target metric
Happy-path reorder **≤ 2 taps** (vs ~8–12 for a fresh order) — measured in usability testing.

---

## Build order & status
- [x] 0. Project restructured for reorder flow; frontend prompt written
- [x] 1. Backend: FastAPI scaffold + seed data (users, restaurants, orders)
- [x] 2. Backend: order history + "usuals" detection
- [x] 3. Backend: `/reorder` with context preservation + edge-case detection
- [x] 4. Backend: `/reorder/resolve` + `/orders/place` + `/metrics/session`
- [x] 5. Backend: tests (happy path + every edge case) — 17/17 passing
- [x] 6. docs/: problem-framing, edge-cases, metrics
- [x] 7. Integration: backend adapted to the frontend contract; FE typechecks + boots (see INTEGRATION.md)
