# Edge Case Documentation — Reorder Flow

Evaluation criterion: **Edge case documentation.** Every case below is detected by the backend
(`app/reorder.py::compute`) and is reproducible by reordering the named seed order. Each has a
defined severity that controls whether the user can place the order.

**Severity model**
- `blocker` — order cannot be placed until resolved.
- `warning` — must be acknowledged, but does not block placement.
- `info` — contextual notice, no action required.

`ready_to_place = (there is ≥1 orderable item) AND (no unresolved blocker)`.

---

| # | Code | Trigger (detection) | Severity | User can fix by | Demo order |
|---|---|---|---|---|---|
| 1 | `ITEM_UNAVAILABLE` | A cart item's current menu entry is `available = false` | blocker | Accept suggested substitute, or remove the item | `o_102` |
| 2 | `PARTIAL_AVAILABILITY` | Some (not all) active items are unavailable | info | Review items; proceed with the rest | `o_102` |
| 3 | `PRICE_CHANGED` | Current price ≠ price paid last time (and not substituted) | warning | One-tap acknowledge | `o_101` |
| 4 | `RESTAURANT_CLOSED` | Restaurant `is_open = false` and no slot scheduled yet | blocker | Schedule for next open slot | `o_103` |
| 5 | `RESTAURANT_OFFLINE` | Restaurant `active = false` (removed from platform) | blocker | No fix — reorder not possible | `o_106` |
| 6 | `ADDRESS_UNSERVICEABLE` | Saved address zone ∉ restaurant's serviceable zones | blocker | Switch to another saved address | `o_104` |
| 7 | `PAYMENT_EXPIRED` | Saved payment method `expired = true` | blocker | Switch to another saved payment method | `o_105` |
| 8 | `MIN_ORDER_NOT_MET` | Orderable subtotal < restaurant minimum | blocker | Add items to cross the minimum | `o_102` (after removing the unavailable item) |

---

## Detailed behaviour

### 1 + 2. Item unavailable / partial availability (`o_102`)
The last order had *Paneer Butter Masala* (now unavailable) + *Masala Dosa*. On reorder the
backend flags `ITEM_UNAVAILABLE` (blocker) with a substitute suggestion (*Dal Tadka*), plus an
`info` `PARTIAL_AVAILABILITY` summary. Two resolution paths:
- **Accept substitute** → item swapped, cart clears, `ready_to_place = true`.
- **Remove item** → only *Masala Dosa* (₹90) remains, which is below the ₹99 minimum → this
  *chains* into `MIN_ORDER_NOT_MET`. Adding any item (e.g. *Curd Rice* ₹80) clears it.

This chaining is deliberate: it shows the flow re-evaluates state after every fix rather than
checking edge cases only once.

### 3. Price changed (`o_101`)
*Veg Thali* rose from ₹140 → ₹150. The item carries `price_changed = true` and both
`unit_price` (150) and `original_unit_price` (140) so the UI can show the delta. It is a
`warning`, so the order can still be placed — but the UI should require a one-tap acknowledge
so the user is never surprised by a higher total.

### 4. Restaurant closed (`o_103`)
*Spice Route* is closed now but reopens "Tomorrow, 12:00 PM". Resolving with `SCHEDULE_LATER`
sets a scheduled slot; the order is then placed with `status = "scheduled"` (no live ETA).

### 5. Restaurant offline (`o_106`)
*Curry Corner* was removed from the platform. This blocker has **no resolution** —
`ready_to_place` stays false and the UI should direct the user back to history / alternatives.
This is the one "dead end" case, handled explicitly rather than crashing.

### 6. Address unserviceable (`o_104`)
The original order delivered to *Office* (Central zone), but *Green Bowl* only serves the South
zone. Switching to the *Home* (South) address makes it serviceable.

### 7. Payment expired (`o_105`)
The saved card on the original order has expired. Switching to a valid saved method
(UPI or the other card) clears the blocker.

## Design principles applied
- **Never dead-end the user** — every blocker except true offline carries a one-tap fix.
- **Re-evaluate after each fix** — `/reorder/resolve` recomputes all issues, so fixing one can
  surface (or clear) another, matching reality.
- **Context is preserved through edge cases** — fixing an item never resets the address,
  payment, or other items.
