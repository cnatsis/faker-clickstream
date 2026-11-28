# Changelog

## Unreleased

Breaking:

  - Requires Python 3.12 or newer (3.13 recommended).

Fixes:

  - Sessions no longer corrupt the shared event list. Previously, generating sessions gradually renamed most events
    to `Search`.
  - `Login`, `Logout`, `CheckOrderStatus` and `CheckoutAsGuest` are now generated; before, they never appeared.
  - An event rejected for unmet dependencies no longer counts as having happened (e.g. no `CompleteOrder` after a
    rejected `Checkout`).
  - `event()` no longer returns the fused name `CheckoutAsGuestCompleteOrder`.
  - Removed 45 addresses from the IP list that can't be client IPs (multicast, reserved, carrier-grade NAT).

Features:

  - `Faker.seed()` / `seed_instance()` now make output reproducible; `session_clickstream()` accepts an optional
    `start_time` to fix timestamps.
  - About 30% of sessions start with an anonymous user (`user_id` `0`); `Login` assigns them an id.
  - `CheckoutAsGuest` now requires an `AddToCart` first.
  - `product_id` in cart events is now the `id` of a real product from the phone catalog (previously a random number
    from 1 to 999999), picked by popularity like search queries.
  - The cart tracks quantities: `IncreaseQuantity` / `DecreaseQuantity` act on a product already in the cart and
    report its new quantity; `DecreaseQuantity` now carries `product_id` and `quantity` metadata.
  - `AddToCart` adds the last searched product 70% of the time.
  - `Checkout` requires a logged-in user; `Checkout`, `CheckoutAsGuest` and `CompleteOrder` require a non-empty cart.
  - `CompleteOrder` empties the cart and carries an `order_id`; a later `CheckOrderStatus` refers to that order.
  - Event gaps average 40 seconds instead of growing with each event (a 25-event session used to span ~2.5 hours;
    the median is now under 10 minutes).
  - Realistic session shape: ~35% of sessions bounce after one event, median length is 3, and sessions tend to end
    after `CompleteOrder` or `Logout`. `rand_session_max_size` is now a cap rather than the top of a uniform range.
  - The next event depends on the previous one (Search → AddToCart → Checkout → CompleteOrder) and is chosen only
    among events allowed at that point, instead of falling back to `Search`. Roughly 30% of sessions add to cart,
    ~7% order, ~80% of carts are abandoned.
  - At most one `Checkout`/`CheckoutAsGuest` and one `AddPromoCode` per order; guests can use promo codes.
  - Event popularity rebalanced (`AddToCart` 15, `Login` 20, `CheckOrderStatus` 25), visible in `weighted_event()`.
  - Search queries read like what people type: brand and short model name without storage, SKU, SIM or colour
    (`"Samsung Galaxy S20 FE"`, `"redmi note 9"`), often in lowercase.
  - User agents replaced with current browsers, 65% phones / 30% desktops / 5% tablets (previously ~1000 strings
    from around 2015).
  - Traffic channels are weighted (organic search most common) instead of uniform.
  - Phone data moved from `mobile_phones.py` to the `mobile_phones.json` package data file; `mobile_phones` is still
    importable.

## 0.1.1 (2022-04-02)

Features:

  - Include more IP addresses in the list.
  - Add default `Unknown` label on products with empty `os` info.
  
## 0.1.0 (2022-03-29)

Initial release.
