# Clickstream Faker Provider for Python

- [Clickstream Faker Provider for Python](#clickstream-faker-provider-for-python)
  * [Purpose](#purpose)
  * [Installation](#installation)
  * [Usage](#usage)
  * [Features](#features)
  * [Contributing](#contributing)

## Purpose

This is a custom `Faker` provider for Python that generates clickstream session data. Data generated from this provider
represent user clickstream sessions on an online e-commerce site that sells mobile phones.

## Installation

The Clickstream Faker Provider for Python is available to install from PyPi using `pip`. It requires Python 3.12 or newer (3.13 recommended).

```bash
pip install faker_clickstream
```

## Usage

Sample code of Clickstream Provider usage.

```python
from faker import Faker
from faker_clickstream import ClickstreamProvider

fake = Faker()
fake.add_provider(ClickstreamProvider)
fake.session_clickstream()

# or...
fake.session_clickstream(rand_session_max_size=50)  # at most 50 events
```

### Reproducible sessions

All randomness comes from the Faker generator, so seeding makes the output reproducible. Event timestamps are
offset from the current time by default; pass `start_time` to fix them too.

```python
from datetime import datetime

fake.seed_instance(42)
fake.session_clickstream(start_time=datetime(2022, 3, 28, 12, 0))  # same output on every run
```

The `session_clickstream()` method returns an array of JSON objects that represents a unique web session, with at most
`rand_session_max_size` events (25 by default). Most sessions are much shorter; see [Features](#features).

An example response object is the below:

```json
[
  {
    "ip": "9.119.131.109",
    "user_id": 825298,
    "user_agent": "Mozilla/5.0 (Android 14; Mobile; rv:138.0) Gecko/138.0 Firefox/138.0",
    "session_id": "7aaf9e01b2a03c9aa3b47d6cc3c269cb672e7f17c5cacb46251dbfc3808a0238",
    "event_time": "28/03/2025 23:05:54.112872",
    "event_name": "Search",
    "channel": "Social media",
    "metadata": {
      "query": "Samsung Galaxy S10"
    }
  },
  {
    "ip": "9.119.131.109",
    "user_id": 825298,
    "user_agent": "Mozilla/5.0 (Android 14; Mobile; rv:138.0) Gecko/138.0 Firefox/138.0",
    "session_id": "7aaf9e01b2a03c9aa3b47d6cc3c269cb672e7f17c5cacb46251dbfc3808a0238",
    "event_time": "28/03/2025 23:07:05.146230",
    "event_name": "Search",
    "channel": "Social media",
    "metadata": {
      "query": "Motorola"
    }
  },
  {
    "ip": "9.119.131.109",
    "user_id": 825298,
    "user_agent": "Mozilla/5.0 (Android 14; Mobile; rv:138.0) Gecko/138.0 Firefox/138.0",
    "session_id": "7aaf9e01b2a03c9aa3b47d6cc3c269cb672e7f17c5cacb46251dbfc3808a0238",
    "event_time": "28/03/2025 23:07:23.439271",
    "event_name": "AddToCart",
    "channel": "Social media",
    "metadata": {
      "product_id": 683,
      "quantity": 3
    }
  },
  {
    "ip": "9.119.131.109",
    "user_id": 825298,
    "user_agent": "Mozilla/5.0 (Android 14; Mobile; rv:138.0) Gecko/138.0 Firefox/138.0",
    "session_id": "7aaf9e01b2a03c9aa3b47d6cc3c269cb672e7f17c5cacb46251dbfc3808a0238",
    "event_time": "28/03/2025 23:08:08.094646",
    "event_name": "CheckoutAsGuest",
    "channel": "Social media",
    "metadata": {}
  }
]
```

## Features

Sessions are built to look like real traffic on a phone shop:

- **Session length**: about 35% of sessions bounce after one event; the median is 3 events, with a tail up to
  `rand_session_max_size`. Sessions tend to end after `CompleteOrder` or `Logout`.
- **Funnels**: the next event depends on the previous one (Search → AddToCart → Checkout → CompleteOrder), and only
  events that make sense at that point can happen. About 30% of sessions add to cart, ~7% place an order, and ~80% of
  carts are abandoned.
- **Timing**: events are on average 40 seconds apart.
- **Visitors**: about 30% start anonymous (`user_id` of `0`) until they log in. Traffic is mostly mobile (65% phones,
  30% desktops, 5% tablets) with current browser user agents, and arrives mostly from organic search.
- **Products**: drawn from a catalog of mobile phones, popular ones more often. Searches read like what people type
  (`"Samsung Galaxy S20 FE"`, `"redmi note 9"`, `"Apple"`), and `AddToCart` usually adds the product just searched for.

Each session's `ip`, `user_agent`, `session_id` and `channel` stay the same for all its events.

The events are:

- `Search` (`metadata.query`)
- `AddToCart` (`metadata.product_id`, `metadata.quantity` added)
- `DeleteFromCart` (only while the cart is not empty; removes the product)
- `IncreaseQuantity` (a product already in the cart; `metadata.quantity` is its new quantity)
- `DecreaseQuantity` (a product in the cart with quantity above 1; `metadata.quantity` is its new quantity)
- `AddPromoCode` (once per checkout, after `Checkout` or `CheckoutAsGuest`)
- `Checkout` (only while logged in, with a non-empty cart; once per order)
- `Login` (only while logged out; gives an anonymous user a `user_id`)
- `Logout` (only while logged in)
- `CheckoutAsGuest` (only while logged out, with a non-empty cart; once per order)
- `CompleteOrder` (after a checkout; empties the cart; `metadata.order_id`)
- `CheckOrderStatus` (only while logged in; `metadata.order_id` is the session's latest order, or an earlier one)

### Tuning

The rates above come from module-level constants and the Event catalog:

- `faker_clickstream/session.py`: `BOUNCE_RATE`, `ANONYMOUS_SESSION_SHARE`, `MEAN_EVENT_GAP_SECONDS`, `CHANNEL_SHARES`
- `faker_clickstream/event_catalog.py`: `SEARCH_TO_CART_SHARE`, `DEFAULT_EXIT_CHANCE`, and per event its `popularity`,
  `followed_by` boosts and `exit_chance`
- `faker_clickstream/user_agents.py`: `DEVICE_SHARES`
- `faker_clickstream/product_catalog.py`: `LOWERCASE_QUERY_SHARE`

## Contributing

Feel free to support this project and contribute! Support this project by giving a star!