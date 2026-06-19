# Problem Framing — Frictionless Reorder

Evaluation criterion: **Clear problem framing with user evidence.**

## The problem
People who eat from the same few places every week still re-do the *entire* ordering journey
each time — pick the restaurant, re-add each item, re-apply customisations, re-confirm address
and payment. For a *habitual, repeating* purchase this is pure friction: ~8–12 taps to recreate
an order the user has already placed many times. The friction causes drop-off, accidental wrong
orders (forgotten customisation), and pushes price-sensitive daily users toward calling the
restaurant directly.

**Reframed as a job-to-be-done:**
> "When it's a workday and I want the lunch I always get, help me get that exact order on its
> way in seconds, without re-deciding or re-typing anything — and warn me if something changed."

## Who (personas)
1. **Daily-lunch Ravi (office-goer, Central Bengaluru).** Orders the same thali 4–5×/week from
   one tiffin place. Wants speed; hates re-entering his order during a 10-minute break.
   *Pain:* repetitive flow; occasionally the item is sold out and he has to start over.
2. **Weekly-routine Meera (WFH professional).** Reorders a fixed healthy bowl every few days.
   *Pain:* prices creep up and she only notices at payment; sometimes her saved card expires.
3. **Family-dinner Khan household.** Same weekend order from a favourite restaurant.
   *Pain:* restaurant is sometimes closed at order time; they don't know when to reorder.

These personas map directly to the edge cases the flow handles (sold-out, price change,
expired payment, closed restaurant).

## Evidence
- **Primary (to be collected):** a 5-user usability test comparing baseline vs reorder flow —
  protocol and results template in `metrics.md`. This produces the headline tap-reduction number.
- **Behavioural signal:** repeat-order frequency in the data — the backend marks an order a
  "weekly usual" when `order_count ≥ 4` and `cadence ≤ 8 days`. In the seed, 4 of 7 orders
  qualify, i.e. the majority of activity is *repeat* behaviour — exactly the behaviour a reorder
  flow should optimise.
- **Qualitative (well-established in food delivery):** repeat customers expect 1-tap reordering;
  the dominant friction in habitual ordering is re-doing context the app already knows.

> Honesty note for the reflection/video: the personas are representative (not named real users);
> the *quantitative* evidence comes from the usability test in `metrics.md`. Lead the video with
> that measured before/after number.

## Scope (what we deliberately did and didn't build)
- **In scope:** the reorder path — surface usuals, one-tap rebuild with full context, graceful
  edge-case handling, measurable taps.
- **Out of scope (stated, not forgotten):** discovery/search, restaurant onboarding, real
  payments, live order tracking. Keeping scope tight is the point — the brief is about the
  *reorder* moment.

## Success criteria
- Happy-path reorder ≤ 2 taps, **0** context fields re-entered.
- Every edge case has a clear, one-action recovery (no dead ends except true offline).
- Measured tap reduction vs baseline demonstrated in testing.
