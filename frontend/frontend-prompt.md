# Frontend Build Prompt — Frictionless Meal Reorder Flow

> Paste this into your frontend tool / use it as your build spec.
> It defines **behavior, flow, edge cases, and the API contract only**.
> **It intentionally says nothing about visual design** — colours, typography, spacing,
> branding, imagery, and overall look & feel are 100% your call.

---

## Build prompt (copy from here)

You are building the **frontend for a meal-reordering app** focused on **one feature: a
frictionless reorder flow** for users who order the same meals every week (think an India
food-delivery / tiffin app — Swiggy/Zomato-style context).

**The product goal (from the challenge brief):**
> Create a frictionless reorder flow for users who order the same meals weekly.
> Reduce taps, preserve context, handle edge cases.

Optimise the build against three principles:
1. **Reduce taps** — reordering a usual meal should take **at most 2 taps** from app open to
   order placed on the happy path. Instrument and display the tap count (see "Metrics" below).
2. **Preserve context** — a reorder must carry over the previous order's items, quantities,
   item customisations, delivery address, and payment method automatically. The user re-enters
   nothing on the happy path.
3. **Handle edge cases gracefully** — when something changed since last time, surface it inline
   on the review screen with a clear one-action fix. Never dead-end the user.

### Screens / components (functional only — style them however you want)
1. **Home / "Your Usuals"**
   - Loads order history from the API and surfaces the recurring weekly order(s) at the top.
   - Each usual shows: restaurant name, a short item preview, total, how often ordered.
   - A primary **Reorder** action on each usual. Tapping it is **tap #1** → calls `POST /reorder`
     and goes straight to the Review screen. No intermediate browsing.
2. **Reorder Review (the core screen)**
   - Pre-filled from the `POST /reorder` response: items + customisations, delivery address,
     payment method, and price total — all editable but requiring no edits on the happy path.
   - Renders any `issues[]` returned by the API as inline, actionable banners (see edge cases).
   - A primary **Place order** action = **tap #2** → calls `POST /orders/place`. Disabled only
     while a `blocker`-severity issue is unresolved.
3. **Confirmation**
   - Shows order id, status (confirmed or scheduled), ETA / scheduled time, total.
4. **Order History (secondary)**
   - Full list of past orders; each can also be reordered.

### Edge cases to handle on the Review screen
Each maps to an `issue.code` from the API. For every issue, show the message and the suggested
fix as a single tap action; re-call `POST /reorder/resolve` and re-render the updated cart.

| issue.code | What the UI must let the user do |
|---|---|
| `ITEM_UNAVAILABLE` | Accept suggested substitute, or remove the item. |
| `PARTIAL_AVAILABILITY` | Show which items dropped; let user proceed with the rest. |
| `PRICE_CHANGED` | Show old → new price; require a one-tap acknowledge. |
| `RESTAURANT_CLOSED` | Offer "Schedule for next open slot" (slot comes from API). |
| `RESTAURANT_OFFLINE` | Explain unavailable; link to history (no reorder possible). |
| `ADDRESS_UNSERVICEABLE` | Prompt to pick another saved address. |
| `PAYMENT_EXPIRED` | Prompt to pick another saved payment method. |
| `MIN_ORDER_NOT_MET` | Show the gap to minimum; prompt to add items. |

`severity` drives behavior: `blocker` disables Place-order until resolved; `warning` requires
acknowledge; `info` is dismissible.

### Backend API contract (already being built — integrate against this exactly)
- Base URL from env var (e.g. `VITE_API_BASE_URL`), default `http://localhost:8000/api`.
- Identify the user with header `X-User-Id: u_demo` (demo auth; no login screen needed).
- All responses are JSON. On network/dev failure, fall back to local mock data of the same shape.

```
GET  /api/orders/history          -> { orders: OrderSummary[] }
GET  /api/orders/{order_id}        -> OrderDetail
POST /api/reorder                  body: { source_order_id }            -> ReorderCart
POST /api/reorder/resolve          body: { cart_id, resolutions: Resolution[] } -> ReorderCart
POST /api/orders/place             body: { cart_id }                    -> Confirmation
POST /api/metrics/session          body: SessionMetric                  -> { ok: true }
```

```jsonc
// OrderSummary
{ "order_id":"o_101","restaurant_id":"r_1","restaurant_name":"Annapurna Tiffins",
  "items_preview":"2× Veg Thali, 1× Masala Dosa","item_count":3,"total":430,
  "last_ordered_at":"2026-06-12","order_count":11,"is_weekly_usual":true,"cadence_days":7 }

// ReorderCart  (response of /reorder and /reorder/resolve)
{ "cart_id":"c_abc","source_order_id":"o_101",
  "restaurant":{ "id":"r_1","name":"Annapurna Tiffins","is_open":true,
                 "next_open_slot":null,"serviceable":true },
  "items":[ { "item_id":"i_1","name":"Veg Thali","qty":2,
              "customizations":["No onion","Extra roti"],
              "unit_price":150,"original_unit_price":140,
              "available":true,"price_changed":true,"substitute":null } ],
  "delivery_address":{ "id":"a_1","label":"Home","line":"...","serviceable":true },
  "payment_method":{ "id":"p_1","label":"UPI · ****@oksbi","type":"upi","expired":false },
  "subtotal":430,"original_subtotal":420,"delivery_fee":29,"total":459,
  "min_order_value":99,"min_order_met":true,
  "issues":[ { "code":"PRICE_CHANGED","severity":"warning",
               "message":"Veg Thali is now ₹150 (was ₹140).","item_id":"i_1",
               "suggested_action":"ACKNOWLEDGE_PRICE" } ],
  "ready_to_place":true }

// Resolution (sent to /reorder/resolve)
{ "code":"ITEM_UNAVAILABLE","item_id":"i_2","action":"ACCEPT_SUBSTITUTE",
  "value":null }   // value carries address_id / payment_id / slot when relevant

// Confirmation
{ "order_id":"o_205","status":"confirmed","eta_minutes":35,
  "scheduled_for":null,"total":459 }

// SessionMetric  (POST when the flow ends)
{ "session_id":"s_xyz","taps":2,"duration_ms":4200,"completed":true,
  "edge_cases":["PRICE_CHANGED"] }
```

### Metrics (required by the challenge — criterion: measurable outcomes from testing)
- Count every user tap from app-open to order-placed; keep a visible (toggleable) tap counter.
- Track time from app-open to confirmation.
- On flow end, `POST /api/metrics/session` with the payload above.
- Goal to prove in testing: **happy-path reorder ≤ 2 taps** vs a typical fresh order (~8–12 taps).

### Constraints (important)
- **Do NOT impose any visual design.** No colour palette, no fonts, no theme, no brand, no
  icon set, no imagery decisions. Use neutral, unstyled or minimally-styled, semantic markup
  so a design system can be layered on afterward. The developer will own all aesthetics.
- Keep accessibility correct (labels, focus order, keyboard/tap targets) — that's behaviour,
  not aesthetics.
- Use your framework of choice; keep state simple; make the API base URL configurable.

### Done = (acceptance criteria)
- [ ] Happy-path reorder completes in ≤ 2 taps and re-enters no context.
- [ ] All 8 edge-case `issue.code`s render an inline, one-action fix and re-fetch the cart.
- [ ] Place-order is blocked only while a `blocker` issue is unresolved.
- [ ] Tap count + duration tracked and posted to `/metrics/session`.
- [ ] Integrates with the live API contract above (mock fallback for offline dev).

## (end of build prompt)
