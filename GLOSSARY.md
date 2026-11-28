# Glossary

**Session**: one visitor's sequence of clickstream events. `ip`, `user_agent`, `session_id` and `channel` stay the same throughout; `user_id` can change once, on `Login`.

**Event**: one thing that happens in a session (`Search`, `AddToCart`, …), emitted as a dict with `event_name`, `event_time` and `metadata`.

**Event catalog**: the single list of Event definitions (`faker_clickstream/event_catalog.py`). The source of truth for which events exist and how they behave; `event_constants.events` and `weighted_events` are derived from it.

**Event definition**: one row of the Event catalog. Owns the event's popularity, its dependencies (events that must have been seen), its precondition on Session state, and how it changes that state and builds its metadata.

**Session state**: what a session remembers between events: the current `user_id`, whether the user is logged in, which events have been seen, the Cart, the last searched Product, and the session's Orders.

**Eligible**: an Event definition is eligible when its dependencies and precondition hold for the current Session state. A picked event that isn't eligible becomes a `Search`.

**Anonymous user**: a user with `user_id` `0`. `Login` gives them a real id.

**Product**: a mobile phone the simulated shop sells; one entry in `mobile_phones.json`. Its `id` is the `product_id` in cart events.

**Product catalog**: the full list of Products (`faker_clickstream/product_catalog.py`). Search, AddToCart and IncreaseQuantity all pick from it, weighted by popularity.

**Cart**: the Products a visitor intends to buy, with a quantity each. Emptied by `CompleteOrder`.

**Order**: what `CompleteOrder` creates from the Cart, identified by `order_id`. `CheckOrderStatus` refers to the session's latest Order when there is one.

**Funnel**: the usual path through a session, Search → AddToCart → Checkout → CompleteOrder. Shaped by each Event definition's `followed_by` boosts.

**Exit chance**: the probability that a session ends right after a given event. High after `CompleteOrder` and `Logout`.

**Bounce**: a session that ends after its first event (`BOUNCE_RATE`).

**Cart abandonment**: a session that adds to the Cart but never completes an Order.
