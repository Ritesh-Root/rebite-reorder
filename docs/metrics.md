# Outcome Metrics & Testing

Evaluation criterion: **Measurable outcome metrics from testing.** This defines what we measure,
how, the target, and where to record real results from the usability test.

## Primary metric: taps-to-reorder
**Definition:** number of user taps from app open to order placed, for a returning user
reordering a usual meal.

### Baseline — ordering the same meal "fresh" (no reorder flow)
| Step | Tap |
|---|---|
| Select restaurant from list/search | 1 |
| Open menu, tap item 1 | 2 |
| Set customisation (e.g. "No onion") | 3 |
| Add item 1 to cart | 4 |
| Tap item 2 | 5 |
| Add item 2 to cart | 6 |
| Go to cart | 7 |
| Confirm delivery address | 8 |
| Select payment method | 9 |
| Place order | 10 |
**Baseline ≈ 8–12 taps** (10 typical).

### Reorder flow (this build)
| Step | Tap |
|---|---|
| Tap "Reorder" on the usual (Home screen) | 1 |
| Tap "Place order" on the pre-filled review | 2 |
**Target = 2 taps on the happy path → ~80% reduction.**

Edge-case paths add **one tap per fix** (e.g. accept substitute = +1). Even a 2-issue reorder
stays at ~4 taps, still far below baseline.

## Secondary metrics
- **Time-to-reorder** (app open → confirmation), seconds.
- **Reorder completion rate** (% of started reorders that reach confirmation).
- **Edge-case resolution rate** (% of surfaced blockers resolved without abandoning).
- **Context-reentry count** — fields the user had to re-enter (target: **0** on happy path).

## How it's captured
The frontend counts every tap and the elapsed time, then POSTs to `/api/metrics/session`:
```json
{ "session_id": "s_xyz", "taps": 2, "duration_ms": 4200,
  "completed": true, "edge_cases": ["PRICE_CHANGED"] }
```
The backend stores these (`store.METRICS`) so we can report real, measured numbers — not claims.

## Usability test protocol (run this to produce the evidence)
1. **Participants:** 5 users who order food weekly (5 is enough to surface ~85% of usability issues).
2. **Task A (baseline):** "Order the meal you usually get." — using a standard order flow. Record taps + time.
3. **Task B (reorder):** "Reorder your usual." — using this flow. Record taps + time.
4. **Task C (edge case):** seed an unavailable item; ask them to still complete the reorder. Record success + taps.
5. **Capture:** taps, time, completion, and one subjective ease rating (1–5) per task.

## Results (fill in after testing)
| Metric | Baseline | Reorder flow | Δ |
|---|---|---|---|
| Avg taps | _e.g. 10_ | _e.g. 2_ | _−80%_ |
| Avg time (s) | | | |
| Completion rate | | | |
| Context fields re-entered | _~6_ | _0_ | |
| Ease rating (1–5) | | | |
| Edge-case resolution rate | n/a | | |

> Put the filled table + 1–2 user quotes into the final report and the video — that is the
> "measurable outcome from testing" the judges are scoring.
