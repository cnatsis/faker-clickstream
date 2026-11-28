# Glossary

**Session**: one visitor's sequence of clickstream events. `ip`, `user_agent`, `session_id` and `channel` stay the same throughout; `user_id` can change once, on `Login`.

**Event**: one thing that happens in a session (`Search`, `AddToCart`, …), emitted as a dict with `event_name`, `event_time` and `metadata`.

**Event catalog**: the single list of Event definitions (`faker_clickstream/event_catalog.py`). The source of truth for which events exist and how they behave; `event_constants.events` and `weighted_events` are derived from it.

**Event definition**: one row of the Event catalog. Owns the event's popularity, its dependencies (events that must have been seen), its precondition on Session state, and how it changes that state and builds its metadata.

**Session state**: what a session remembers between events: whether the user is logged in, which events have been seen, the Cart and the last searched Product. What outlives the session (user id, Orders) belongs to the Visitor.

**Eligible**: an Event definition is eligible when its dependencies and precondition hold for the current Session state. A picked event that isn't eligible becomes a `Search`.

**Anonymous user**: a Visitor with `user_id` `0`. Their first `Login` gives them a real id, which they keep in later sessions.

**Product**: a mobile phone the simulated shop sells; one entry in `mobile_phones.json`. Its `id` is the `product_id` in cart events.

**Product catalog**: the full list of Products (`faker_clickstream/product_catalog.py`). Search, AddToCart and IncreaseQuantity all pick from it, weighted by popularity.

**Cart**: the Products a visitor intends to buy, with a quantity each. Emptied by `CompleteOrder`.

**Order**: what `CompleteOrder` creates from the Cart, identified by `order_id`. `CheckOrderStatus` refers to the session's latest Order when there is one.

**Funnel**: the usual path through a session, Search → AddToCart → Checkout → CompleteOrder. Shaped by each Event definition's `followed_by` boosts.

**Exit chance**: the probability that a session ends right after a given event. High after `CompleteOrder` and `Logout`.

**Bounce**: a session that ends after its first event (`BOUNCE_RATE`).

**Cart abandonment**: a session that adds to the Cart but never completes an Order.

**Visitor**: the browser behind one or more Sessions, identified by `visitor_id` (a cookie). Keeps its device, usual IP, `user_id` once logged in, and Orders between Sessions.

**Returning visitor**: a Visitor starting another Session in an Event stream. Only possible after the Session timeout.

**Session timeout**: 30 minutes of inactivity; analytics tools start a new Session after it, so a Visitor never has two overlapping Sessions.

**Event stream**: events from many overlapping Sessions merged in event-time order (`clickstream_events()`), with Sessions arriving following the Daily cycle.

**Daily cycle**: how the Event stream's arrival rate varies by hour: quiet nights, busy evenings.

**Device affinity**: how a Visitor's device steers the Products they look at (iPhone → Apple).

**Profile**: every tunable value of the simulation in one immutable object; presets "realistic" and "demo". Per-event overrides are **Event tunings**.
