import collections
import copy
import random
from datetime import datetime, timezone

import pytest
from faker import Faker

from faker_clickstream import ClickstreamProvider
from faker_clickstream.event_constants import events, weighted_events
from faker_clickstream.session import simulate_session

START = datetime(2022, 3, 28, 12, 0, 0, tzinfo=timezone.utc)
STATIC_FIELDS = ('ip', 'user_agent', 'session_id', 'channel')


_cache = {}


def sessions(n=300, max_size=25):
    """Sessions from a fixed seed; generated once per (n, max_size) and shared across tests (read-only)."""
    if (n, max_size) not in _cache:
        rng = random.Random(42)
        _cache[(n, max_size)] = [simulate_session(rng, START, max_size) for _ in range(n)]
    return _cache[(n, max_size)]


def test_catalog_is_not_mutated_by_sessions():
    before = copy.deepcopy(weighted_events)
    sessions()
    assert weighted_events == before


def test_same_seed_and_start_time_give_same_session():
    assert simulate_session(random.Random(7), START) == simulate_session(random.Random(7), START)


def test_faker_seed_makes_provider_reproducible():
    fake = Faker()
    fake.add_provider(ClickstreamProvider)
    fake.seed_instance(123)
    a = fake.session_clickstream(start_time=START)
    fake.seed_instance(123)
    b = fake.session_clickstream(start_time=START)
    assert a == b


@pytest.mark.parametrize('max_size', [1, 5, 50])
def test_session_size_within_bounds(max_size):
    for s in sessions(n=50, max_size=max_size):
        assert 1 <= len(s) <= max_size


def test_static_fields_constant_within_session():
    for s in sessions():
        for field in STATIC_FIELDS:
            assert len({e[field] for e in s}) == 1


def test_event_times_start_at_start_time_and_never_go_back():
    for s in sessions():
        times = [datetime.fromisoformat(e['event_time']) for e in s]
        assert times[0] == START
        assert times == sorted(times)


def test_dependent_events_only_after_their_dependency():
    # A rejected event becomes Search and must not count as seen.
    deps = {e['name']: e['dependsOn'] for e in weighted_events}
    for s in sessions():
        seen = set()
        for e in s:
            if deps[e['event_name']]:
                assert seen & set(deps[e['event_name']]), e['event_name']
            seen.add(e['event_name'])


def test_every_event_occurs():
    emitted = {e['event_name'] for s in sessions(n=2000) for e in s}
    assert emitted == set(events)


def test_login_state_rules():
    for s in sessions(n=2000):
        logged_in = False
        for e in s:
            name = e['event_name']
            if name == 'Login':
                assert not logged_in, 'Login while already logged in'
                assert e['user_id'] != 0, 'Login must identify the user'
                logged_in = True
            elif name == 'Logout':
                assert logged_in
                logged_in = False
            elif name == 'CheckOrderStatus':
                assert logged_in
                assert 'order_id' in e['metadata']
            elif name == 'CheckoutAsGuest':
                assert not logged_in
            elif name == 'Checkout':
                assert logged_in


def test_anonymous_user_keeps_id_zero_until_login():
    for s in sessions(n=1000):
        if s[0]['user_id'] != 0:
            continue
        for e in s:
            if e['event_name'] == 'Login':
                break
            assert e['user_id'] == 0


def test_delete_from_cart_always_names_a_product():
    for s in sessions(n=1000):
        for e in s:
            if e['event_name'] == 'DeleteFromCart':
                assert 'product_id' in e['metadata']


def test_cart_replays_consistently():
    """Rebuild the cart from the events alone; every event must agree with it."""
    for s in sessions(n=1000):
        cart = {}
        for e in s:
            name, md = e['event_name'], e['metadata']
            if name == 'AddToCart':
                cart[md['product_id']] = cart.get(md['product_id'], 0) + md['quantity']
            elif name == 'IncreaseQuantity':
                assert md['quantity'] == cart[md['product_id']] + 1
                cart[md['product_id']] = md['quantity']
            elif name == 'DecreaseQuantity':
                assert cart[md['product_id']] > 1
                assert md['quantity'] == cart[md['product_id']] - 1
                cart[md['product_id']] = md['quantity']
            elif name == 'DeleteFromCart':
                del cart[md['product_id']]
            elif name in ('Checkout', 'CheckoutAsGuest'):
                assert cart, name + ' with an empty cart'
            elif name == 'CompleteOrder':
                assert cart, 'CompleteOrder with an empty cart'
                cart = {}


def test_add_to_cart_mostly_follows_the_last_search():
    from faker_clickstream.product_catalog import PRODUCTS, candidate_search_terms
    terms = {p['id']: {t.lower() for t in candidate_search_terms(p)} for p in PRODUCTS}
    after_search = matching = 0
    for s in sessions(n=2000):
        last_query = None
        for e in s:
            if e['event_name'] == 'Search':
                last_query = e['metadata']['query']
            elif e['event_name'] == 'AddToCart' and last_query is not None:
                after_search += 1
                matching += last_query.lower() in terms[e['metadata']['product_id']]
    # 70% follow the search; a few random picks also happen to share a brand or OS
    assert 0.65 < matching / after_search < 0.9


def test_check_order_status_refers_to_this_sessions_latest_order():
    checked = 0
    for s in sessions(n=2000):
        latest_order = None
        for e in s:
            if e['event_name'] == 'CompleteOrder':
                latest_order = e['metadata']['order_id']
            elif e['event_name'] == 'CheckOrderStatus' and latest_order is not None:
                assert e['metadata']['order_id'] == latest_order
                checked += 1
    assert checked


def test_event_gaps_are_realistic():
    gaps = []
    for s in sessions(n=1000):
        times = [datetime.fromisoformat(e['event_time']) for e in s]
        gaps += [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    assert min(gaps) >= 1
    assert 20 < sum(gaps) / len(gaps) < 50  # tens of seconds, not growing with session length


def test_event_names_list_matches_catalog():
    assert events == [e['name'] for e in weighted_events]


def test_cart_product_ids_are_catalog_products():
    from faker_clickstream.product_catalog import PRODUCTS
    ids = {p['id'] for p in PRODUCTS}
    for s in sessions():
        for e in s:
            if 'product_id' in e['metadata']:
                assert e['metadata']['product_id'] in ids


def test_search_queries_name_catalog_products():
    from faker_clickstream.product_catalog import PRODUCTS, candidate_search_terms
    terms = {t.lower() for p in PRODUCTS for t in candidate_search_terms(p)}
    for s in sessions():
        for e in s:
            if e['event_name'] == 'Search':
                assert e['metadata']['query'].lower() in terms


def test_ips_are_public_unicast_addresses():
    import ipaddress
    from faker_clickstream.ip import ip_list
    for ip in ip_list:
        address = ipaddress.ip_address(ip)
        assert address.is_global and not address.is_multicast, ip


def test_session_lengths_are_skewed_short_with_a_tail():
    lengths = [len(s) for s in sessions(n=2000)]
    bounce = lengths.count(1) / len(lengths)
    assert 0.3 < bounce < 0.42
    assert sorted(lengths)[len(lengths) // 2] <= 5
    assert max(lengths) > 15


def test_session_never_exceeds_max_size():
    assert max(len(s) for s in sessions(n=300, max_size=3)) <= 3


def test_funnel_rates_are_in_a_realistic_range():
    ss = sessions(n=2000)
    def share(name):
        return sum(any(e['event_name'] == name for e in s) for s in ss) / len(ss)
    assert 0.2 < share('AddToCart') < 0.4
    assert 0.03 < share('CompleteOrder') < 0.12
    carts = [s for s in ss if any(e['event_name'] == 'AddToCart' for e in s)]
    abandoned = sum(not any(e['event_name'] == 'CompleteOrder' for e in s) for s in carts) / len(carts)
    assert 0.65 < abandoned < 0.9


def test_one_checkout_and_at_most_one_promo_code_per_order():
    for s in sessions(n=2000):
        checkouts = promos = 0
        for e in s:
            name = e['event_name']
            if name in ('Checkout', 'CheckoutAsGuest'):
                checkouts += 1
                assert checkouts == 1, 'second checkout before CompleteOrder'
            elif name == 'AddPromoCode':
                promos += 1
                assert promos == 1
            elif name == 'CompleteOrder':
                checkouts = promos = 0


def test_next_event_follows_typical_funnels():
    after = collections.Counter()
    for s in sessions(n=2000):
        for a, b in zip(s, s[1:]):
            if a['event_name'] in ('Checkout', 'CheckoutAsGuest'):
                after[b['event_name']] += 1
    # After a checkout, completing the order is the most likely next step
    assert after.most_common(1)[0][0] == 'CompleteOrder'


def test_search_queries_look_typed_by_a_person():
    for s in sessions():
        for e in s:
            if e['event_name'] == 'Search':
                query = e['metadata']['query']
                assert '(' not in query and 'GB' not in query.upper() and 'SM-' not in query.upper(), query


def test_short_model_strips_storage_sku_sim_and_colour():
    from faker_clickstream.product_catalog import display_brand, short_model
    assert short_model('Galaxy Note20 Ultra 5G SM-N986B 12/512GB Mystic Black (SM-N986BZKH)') == 'Galaxy Note20 Ultra 5G'
    assert short_model('Moto G5s XT1799 4/64GB Black (PA930008CN)') == 'Moto G5s'
    assert short_model('105 Dual Sim 2019 Black (16KIGB01A01)') == '105'
    assert short_model('2720 Flip Red') == '2720 Flip'
    assert short_model('E6S 4/64 GB Meteor Grey (PAJE0031RS)') == 'E6S'
    assert display_brand('HUAWEI') == 'Huawei' and display_brand('LG') == 'LG'


def test_user_agents_are_mostly_mobile_and_modern():
    import re
    agents = [s[0]['user_agent'] for s in sessions(n=2000)]
    mobile = sum('Mobile' in a for a in agents) / len(agents)
    assert 0.6 < mobile < 0.8  # phones (65%) plus iPads, whose Safari also says "Mobile"
    for a in set(agents):
        chrome = re.search(r'(?:Chrome|CriOS)/(\d+)', a)
        assert chrome is None or int(chrome.group(1)) >= 120, a
        assert 'Windows NT 6' not in a and 'Trident' not in a, a


def test_organic_search_is_the_top_channel():
    channels = collections.Counter(s[0]['channel'] for s in sessions(n=2000))
    assert channels.most_common(1)[0][0] == 'Organic search'
