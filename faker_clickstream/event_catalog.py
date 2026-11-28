"""
Event catalog: one Event definition per clickstream event, owning everything about that event —
how popular it is, when it may happen, how it changes the session, and what metadata it carries.

Adding or changing an event means editing exactly one row in ``CATALOG``.

The next event in a session is chosen among the currently eligible events, weighted by popularity times
the previous event's ``followed_by`` boost, so typical funnels emerge (Search -> AddToCart -> Checkout ->
CompleteOrder). After each event the session ends with that event's ``exit_chance``.
"""
import itertools
import random
from types import MappingProxyType
from typing import Callable, Dict, List, Mapping, NamedTuple, Optional, Tuple

from faker_clickstream.product_catalog import pick_product, search_term

ANONYMOUS_USER_ID = 0

# Chance that AddToCart adds the product the visitor last searched for, rather than one found by browsing.
SEARCH_TO_CART_SHARE = 0.7

# Chance that the session ends after an event, unless the event says otherwise.
DEFAULT_EXIT_CHANCE = 0.1

_QUANTITIES = [1, 2, 3, 4, 5]
_QUANTITY_WEIGHTS = [50, 20, 20, 5, 5]


class SessionState:
    """What a session remembers between events."""

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.logged_in = False
        self.seen = set()  # names of events emitted so far (Checkout events are cleared by CompleteOrder)
        self.cart: Dict[int, int] = {}  # product id -> quantity
        self.last_searched: Optional[int] = None  # product id behind the latest Search
        self.orders: List[int] = []  # order ids completed in this session


def _always(state: SessionState) -> bool:
    return True


def _cart_not_empty(state: SessionState) -> bool:
    return bool(state.cart)


def _checking_out(state: SessionState) -> bool:
    return 'Checkout' in state.seen or 'CheckoutAsGuest' in state.seen


def _no_metadata(state: SessionState, rng: random.Random) -> dict:
    return {}


def _boosts(**weights: float) -> Mapping[str, float]:
    return MappingProxyType(weights)


class EventDefinition(NamedTuple):
    name: str
    popularity: int
    depends_on: Tuple[str, ...] = ()
    dependency_filter: str = 'any'  # 'any' or 'all' of depends_on must have been seen
    precondition: Callable[[SessionState], bool] = _always
    apply: Callable[[SessionState, random.Random], dict] = _no_metadata  # updates state, returns metadata
    followed_by: Mapping[str, float] = _boosts()  # weight multipliers for the event that comes next
    exit_chance: float = DEFAULT_EXIT_CHANCE  # chance the session ends right after this event

    def is_eligible(self, state: SessionState) -> bool:
        if self.depends_on:
            checks = [d in state.seen for d in self.depends_on]
            if not (all(checks) if self.dependency_filter == 'all' else any(checks)):
                return False
        return self.precondition(state)

    def happen(self, state: SessionState, rng: random.Random) -> dict:
        """Record this event in the session state and return its metadata."""
        state.seen.add(self.name)
        return self.apply(state, rng)


# --- apply functions ---------------------------------------------------------------------------

def _search(state: SessionState, rng: random.Random) -> dict:
    product = pick_product(rng)
    state.last_searched = product['id']
    return {'query': search_term(rng, product)}


def _add_to_cart(state: SessionState, rng: random.Random) -> dict:
    if state.last_searched is not None and rng.random() < SEARCH_TO_CART_SHARE:
        product_id = state.last_searched
    else:
        product_id = pick_product(rng)['id']
    quantity = rng.choices(_QUANTITIES, weights=_QUANTITY_WEIGHTS, k=1)[0]
    state.cart[product_id] = state.cart.get(product_id, 0) + quantity
    return {'product_id': product_id, 'quantity': quantity}  # quantity added


def _increase_quantity(state: SessionState, rng: random.Random) -> dict:
    product_id = rng.choice(sorted(state.cart))
    state.cart[product_id] += 1
    return {'product_id': product_id, 'quantity': state.cart[product_id]}  # new quantity in cart


def _can_decrease(state: SessionState) -> bool:
    return any(q > 1 for q in state.cart.values())


def _decrease_quantity(state: SessionState, rng: random.Random) -> dict:
    product_id = rng.choice(sorted(p for p, q in state.cart.items() if q > 1))
    state.cart[product_id] -= 1
    return {'product_id': product_id, 'quantity': state.cart[product_id]}  # new quantity in cart


def _delete_from_cart(state: SessionState, rng: random.Random) -> dict:
    product_id = rng.choice(sorted(state.cart))
    del state.cart[product_id]
    return {'product_id': product_id}


def _login(state: SessionState, rng: random.Random) -> dict:
    if state.user_id == ANONYMOUS_USER_ID:
        state.user_id = rng.randint(1, 999999)
    state.logged_in = True
    return {}


def _logout(state: SessionState, rng: random.Random) -> dict:
    state.logged_in = False
    return {}


def _complete_order(state: SessionState, rng: random.Random) -> dict:
    order_id = rng.randint(1, 999999)
    state.orders.append(order_id)
    state.cart.clear()
    # A new order needs a new checkout
    state.seen.difference_update(('Checkout', 'CheckoutAsGuest', 'AddPromoCode'))
    return {'order_id': order_id}


def _check_order_status(state: SessionState, rng: random.Random) -> dict:
    # Most recent order from this session, else an order from an earlier visit
    order_id = state.orders[-1] if state.orders else rng.randint(1, 999999)
    return {'order_id': order_id}


# --- the catalog -------------------------------------------------------------------------------

SEARCH = EventDefinition('Search', 85, apply=_search,
                         followed_by=_boosts(Search=2, AddToCart=1.2), exit_chance=0.12)

CATALOG = (
    SEARCH,
    EventDefinition('AddToCart', 15, apply=_add_to_cart,
                    followed_by=_boosts(Checkout=2.5, CheckoutAsGuest=2, IncreaseQuantity=1.5, Search=1.2)),
    EventDefinition('DeleteFromCart', 55, depends_on=('AddToCart',), precondition=_cart_not_empty,
                    apply=_delete_from_cart, followed_by=_boosts(Search=2)),
    EventDefinition('IncreaseQuantity', 40, depends_on=('AddToCart',), precondition=_cart_not_empty,
                    apply=_increase_quantity, followed_by=_boosts(Checkout=2, CheckoutAsGuest=1.5)),
    EventDefinition('DecreaseQuantity', 40, depends_on=('AddToCart',), precondition=_can_decrease,
                    apply=_decrease_quantity, followed_by=_boosts(Checkout=2, CheckoutAsGuest=1.5)),
    EventDefinition('AddPromoCode', 25, depends_on=('Checkout', 'CheckoutAsGuest'),
                    precondition=lambda s: 'AddPromoCode' not in s.seen,
                    followed_by=_boosts(CompleteOrder=6), exit_chance=0.05),
    EventDefinition('Checkout', 75, depends_on=('AddToCart',),
                    precondition=lambda s: s.logged_in and bool(s.cart) and not _checking_out(s),
                    followed_by=_boosts(AddPromoCode=3, CompleteOrder=5), exit_chance=0.3),
    EventDefinition('Login', 20, precondition=lambda s: not s.logged_in, apply=_login,
                    followed_by=_boosts(CheckOrderStatus=2, Checkout=2, Search=1.2)),
    EventDefinition('Logout', 30, depends_on=('Login',), precondition=lambda s: s.logged_in, apply=_logout,
                    exit_chance=0.7),
    EventDefinition('CheckoutAsGuest', 40, depends_on=('AddToCart',),
                    precondition=lambda s: not s.logged_in and bool(s.cart) and not _checking_out(s),
                    followed_by=_boosts(AddPromoCode=3, CompleteOrder=5), exit_chance=0.3),
    EventDefinition('CompleteOrder', 65, depends_on=('Checkout', 'CheckoutAsGuest'), precondition=_cart_not_empty,
                    apply=_complete_order, followed_by=_boosts(CheckOrderStatus=3, Logout=3), exit_chance=0.45),
    EventDefinition('CheckOrderStatus', 25, depends_on=('Login',), precondition=lambda s: s.logged_in,
                    apply=_check_order_status, followed_by=_boosts(Logout=3), exit_chance=0.3),
)

BY_NAME: Dict[str, EventDefinition] = {e.name: e for e in CATALOG}
_CUM_WEIGHTS = list(itertools.accumulate(e.popularity for e in CATALOG))


def pick_event(rng: random.Random) -> EventDefinition:
    """Pick an Event definition by popularity alone, ignoring session state."""
    return rng.choices(CATALOG, cum_weights=_CUM_WEIGHTS, k=1)[0]


def pick_next_event(rng: random.Random, state: SessionState,
                    previous: Optional[EventDefinition]) -> EventDefinition:
    """Pick the next event among those eligible now, favouring what usually follows ``previous``."""
    boosts = previous.followed_by if previous else {}
    eligible = [e for e in CATALOG if e.is_eligible(state)]  # Search is always eligible
    return rng.choices(eligible, weights=[e.popularity * boosts.get(e.name, 1) for e in eligible], k=1)[0]


def as_dict(definition: EventDefinition) -> dict:
    """Plain-data view of a definition, in the public ``weighted_event()`` shape."""
    return {
        "name": definition.name,
        "popularity": definition.popularity,
        "dependsOn": list(definition.depends_on),
        "dependencyFilter": definition.dependency_filter,
    }
