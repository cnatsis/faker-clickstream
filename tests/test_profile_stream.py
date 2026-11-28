import collections
import itertools
import random
from datetime import datetime, timedelta, timezone

import pytest
from faker import Faker

from faker_clickstream import DEMO, ClickstreamProvider, EventTuning, Profile
from faker_clickstream.product_catalog import PRODUCTS
from faker_clickstream.session import simulate_session
from faker_clickstream.stream import generate_stream
from faker_clickstream.user_agents import platform_of

START = datetime(2025, 3, 28, 0, 0, tzinfo=timezone.utc)
BRAND = {p['id']: p['brand_name'] for p in PRODUCTS}


def sessions(n=1500, profile=None, seed=11):
    rng = random.Random(seed)
    return [simulate_session(rng, START, 25, profile) for _ in range(n)]


def stream(n_sessions=2000, profile=Profile(), seed=5):
    return list(generate_stream(random.Random(seed), START, profile, n_sessions))


def share_with(ss, name):
    return sum(any(e['event_name'] == name for e in s) for s in ss) / len(ss)


@pytest.fixture(scope='module')
def fake():
    f = Faker()
    f.add_provider(ClickstreamProvider)
    return f


# --- Profile ----------------------------------------------------------------------------------------

def test_preset_by_name(fake):
    fake.seed_instance(1)
    by_name = fake.session_clickstream(start_time=START, profile='demo')
    fake.seed_instance(1)
    by_object = fake.session_clickstream(start_time=START, profile=DEMO)
    assert by_name == by_object


@pytest.mark.parametrize('kwargs', [
    {'bounce_rate': 1.5},
    {'gap_scale': -1},
    {'channel_shares': {'Billboards': 1}},
    {'device_shares': {'mobile': 0, 'desktop': 0}},
    {'events': {'Teleport': EventTuning(popularity=1)}},
    {'events': {'Search': EventTuning(followed_by={'Teleport': 2})}},
    {'events': {'Search': EventTuning(exit_chance=2)}},
    {'time_format': 'yesterday'},
])
def test_invalid_profiles_are_rejected(kwargs):
    with pytest.raises(ValueError):
        Profile(**kwargs)


def test_unknown_preset_is_rejected(fake):
    with pytest.raises(ValueError):
        fake.session_clickstream(profile='chaos')


def test_profile_mappings_are_frozen():
    shares = {'Direct': 1}
    profile = Profile(channel_shares=shares)
    shares['Other'] = 1  # caller's dict changes later...
    assert dict(profile.channel_shares) == {'Direct': 1}  # ...the profile doesn't
    with pytest.raises(TypeError):
        profile.channel_shares['Other'] = 1


def test_replace_returns_a_tuned_copy():
    tuned = Profile().replace(bounce_rate=0.5)
    assert tuned.bounce_rate == 0.5 and Profile().bounce_rate == 0.35


def test_event_popularity_zero_removes_the_event_and_what_depends_on_it():
    ss = sessions(profile=Profile(events={'Login': EventTuning(popularity=0)}))
    names = {e['event_name'] for s in ss for e in s}
    assert not names & {'Login', 'Logout', 'CheckOrderStatus', 'Checkout'}


def test_demo_preset_converts_far_more_than_realistic():
    assert share_with(sessions(profile='demo'), 'CompleteOrder') > 2.5 * share_with(sessions(), 'CompleteOrder')


def test_gap_scale_stretches_time():
    def mean_gap(profile):
        gaps = [(datetime.fromisoformat(b['event_time']) - datetime.fromisoformat(a['event_time'])).total_seconds()
                for s in sessions(profile=profile) for a, b in zip(s, s[1:])]
        return sum(gaps) / len(gaps)
    assert 1.7 < mean_gap(Profile(gap_scale=2)) / mean_gap(Profile()) < 2.3


def test_channel_and_device_shares():
    ss = sessions(n=300, profile=Profile(channel_shares={'Direct': 1}, device_shares={'desktop': 1}))
    assert {s[0]['channel'] for s in ss} == {'Direct'}
    assert not any('Mobile' in s[0]['user_agent'] for s in ss)


# --- Output formats -----------------------------------------------------------------------------------

def test_default_time_format_is_iso_8601_utc():
    t = sessions(n=1)[0][0]['event_time']
    assert t == '2025-03-28T00:00:00.000000+00:00'


@pytest.mark.parametrize('time_format,expected', [
    ('epoch_millis', round(START.timestamp() * 1000)),
    ('datetime', START),
    ('legacy', '28/03/2025 00:00:00.000000'),
    ('%Y-%m-%d %H:%M', '2025-03-28 00:00'),
])
def test_time_formats(time_format, expected):
    assert simulate_session(random.Random(1), START, 3, Profile(time_format=time_format))[0]['event_time'] == expected


def test_naive_start_time_is_treated_as_utc():
    naive = START.replace(tzinfo=None)
    profile = Profile(time_format='epoch_millis')
    assert simulate_session(random.Random(1), naive, 3, profile) == simulate_session(random.Random(1), START, 3, profile)


def test_event_ids_are_unique():
    ids = [e['event_id'] for s in sessions() for e in s]
    assert len(ids) == len(set(ids))


# --- Streams -----------------------------------------------------------------------------------------

def test_stream_is_time_ordered_with_the_requested_sessions():
    events = stream(n_sessions=500)
    times = [datetime.fromisoformat(e['event_time']) for e in events]
    assert times == sorted(times)
    assert len({e['session_id'] for e in events}) == 500
    assert times[0] > START


def test_stream_sessions_overlap():
    events = stream(n_sessions=500, profile=Profile(sessions_per_hour=3000))
    switches = sum(a['session_id'] != b['session_id'] for a, b in zip(events, events[1:]))
    assert switches > len({e['session_id'] for e in events}) * 1.5  # interleaved, not one session after another


def test_stream_is_reproducible_and_endless_streams_can_be_sliced(fake):
    fake.seed_instance(3)
    a = list(itertools.islice(fake.clickstream_events(start_time=START), 300))
    fake.seed_instance(3)
    b = list(itertools.islice(fake.clickstream_events(start_time=START), 300))
    assert a == b and len(a) == 300


def test_returning_visitors_share():
    sessions_by_visitor = collections.Counter()
    seen_sessions = set()
    for e in stream():
        if e['session_id'] not in seen_sessions:
            seen_sessions.add(e['session_id'])
            sessions_by_visitor[e['visitor_id']] += 1
    returning = sum(n - 1 for n in sessions_by_visitor.values()) / len(seen_sessions)
    # a bit under the configured 40%: visitors still inside their 30-minute session timeout can't return yet
    assert 0.3 < returning < 0.47


def test_visitors_keep_device_and_user_id_across_sessions():
    agent, user = {}, {}
    for e in stream():
        v = e['visitor_id']
        assert agent.setdefault(v, e['user_agent']) == e['user_agent']
        if user.get(v):
            assert e['user_id'] == user[v], 'a known visitor lost their user id'
        user[v] = e['user_id'] or user.get(v, 0)


def test_order_status_refers_to_the_visitors_latest_order_across_sessions():
    latest, cross_session = {}, 0
    order_session = {}
    for e in stream(n_sessions=4000, profile=Profile(returning_visitor_share=0.7)):
        v = e['visitor_id']
        if e['event_name'] == 'CompleteOrder':
            latest[v] = e['metadata']['order_id']
            order_session[v] = e['session_id']
        elif e['event_name'] == 'CheckOrderStatus' and v in latest:
            assert e['metadata']['order_id'] == latest[v]
            cross_session += order_session[v] != e['session_id']
    assert cross_session  # some visitors came back to check an earlier order


def _starts_by_hour(profile):
    starts = {}
    for e in generate_stream(random.Random(9), START, profile):
        starts.setdefault(e['session_id'], datetime.fromisoformat(e['event_time']))
        if datetime.fromisoformat(e['event_time']) > START + timedelta(days=3):
            break
    return collections.Counter(t.hour for t in starts.values()), len(starts)


def test_daily_cycle_busy_evenings_quiet_nights_and_average_rate():
    by_hour, total = _starts_by_hour(Profile(sessions_per_hour=200))
    assert by_hour[20] > 3 * by_hour[4]
    assert 0.9 < total / (3 * 24 * 200) < 1.1


def test_daily_cycle_can_be_turned_off():
    by_hour, _ = _starts_by_hour(Profile(sessions_per_hour=200, daily_cycle=False))
    assert by_hour[20] < 1.3 * by_hour[4]


# --- Realism -------------------------------------------------------------------------------------------

def _apple_share(profile):
    apple, other = [], []
    for s in sessions(n=3000, profile=profile):
        for e in s:
            if 'product_id' in e['metadata']:
                (apple if platform_of(e['user_agent']) == 'apple' else other).append(
                    BRAND[e['metadata']['product_id']] == 'Apple')
    return sum(apple) / len(apple), sum(other) / len(other)


def test_apple_device_visitors_favour_apple_products():
    on_apple, elsewhere = _apple_share(Profile())
    assert on_apple > 2 * elsewhere


def test_device_affinity_zero_ignores_the_device():
    on_apple, elsewhere = _apple_share(Profile(device_affinity=0))
    assert abs(on_apple - elsewhere) < 0.08


def test_timing_depends_on_the_event():
    gaps = collections.defaultdict(list)
    for s in sessions(n=3000, profile='demo'):
        for a, b in zip(s, s[1:]):
            gap = (datetime.fromisoformat(b['event_time']) - datetime.fromisoformat(a['event_time'])).total_seconds()
            gaps[b['event_name']].append(gap)
    mean = {k: sum(v) / len(v) for k, v in gaps.items()}
    assert mean['IncreaseQuantity'] < 15 < 60 < mean['CompleteOrder']


def test_a_visitors_sessions_never_overlap():
    first, last, visitor_of = {}, {}, {}
    for e in stream():
        t = datetime.fromisoformat(e['event_time'])
        first.setdefault(e['session_id'], t)
        last[e['session_id']] = t
        visitor_of[e['session_id']] = e['visitor_id']
    by_visitor = collections.defaultdict(list)
    for sid in first:
        by_visitor[visitor_of[sid]].append((first[sid], last[sid]))
    for spans in by_visitor.values():
        spans.sort()
        for (_, end), (start, _) in zip(spans, spans[1:]):
            assert start - end >= timedelta(minutes=30)


# --- User agents match the date -------------------------------------------------------------------------

@pytest.mark.parametrize('day,chrome,firefox,safari', [
    (datetime(2022, 3, 28, tzinfo=timezone.utc), (95, 100), (94, 99), (14, 15)),
    (datetime(2024, 6, 1, tzinfo=timezone.utc), (120, 125), (123, 127), (15, 17)),
    (datetime(2026, 11, 28, tzinfo=timezone.utc), (148, 154), (154, 160), (18, 27)),
])
def test_browser_versions_match_the_session_date(day, chrome, firefox, safari):
    import re
    from faker_clickstream.user_agents import pick_user_agent
    rng = random.Random(1)
    agents = [pick_user_agent(rng, moment=day) for _ in range(3000)]
    for pattern, (low, high) in (((r'(?:Chrome|CriOS)/(\d+)', chrome)), (r'Firefox/(\d+)', firefox),
                                 (r'Version/(\d+)', safari)):
        versions = [int(m.group(1)) for a in agents if 'SamsungBrowser' not in a for m in [re.search(pattern, a)] if m]
        assert versions and low <= min(versions) and max(versions) <= high, (pattern, min(versions), max(versions))
        assert collections.Counter(versions).most_common(1)[0][0] == max(versions)  # most run the newest


def test_reduced_and_frozen_user_agent_formats():
    from faker_clickstream.user_agents import pick_user_agent
    rng = random.Random(2)
    late = [pick_user_agent(rng, moment=datetime(2026, 11, 28)) for _ in range(2000)]
    early = [pick_user_agent(rng, moment=datetime(2022, 3, 28)) for _ in range(2000)]
    # Chrome on Android hides the device since the reduced user agent (2023); before, it showed the model
    assert all('Android 10; K)' in a for a in late if 'Android' in a and 'Chrome/' in a and 'Samsung' not in a)
    assert not any('Android 10; K)' in a for a in early)
    # From iOS 26, Safari freezes the reported OS at 18_6
    assert all('OS 18_6 like' in a for a in late if 'iPhone' in a and 'Version/2' in a)


def test_sessions_get_browsers_from_their_own_date():
    import re
    old = simulate_session(random.Random(3), datetime(2022, 3, 28), 1, Profile(device_shares={'desktop': 1}))
    new = simulate_session(random.Random(3), datetime(2026, 11, 28), 1, Profile(device_shares={'desktop': 1}))
    version = lambda s: int((re.search(r'(?:Chrome|Firefox|Version)/(\d+)', s[0]['user_agent'])).group(1))
    assert version(old) < version(new)
