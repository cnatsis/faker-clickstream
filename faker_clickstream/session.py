"""
Session simulation: turns a random source and a start time into one session's clickstream events.

Everything random is drawn from the ``rng`` argument and every timestamp is offset from ``start_time``,
so the same seed and start time always produce the same session. Event rules live in the Event catalog
(``event_catalog.py``); this module only runs them.
"""
import random
from datetime import datetime, timedelta
from typing import List

from faker_clickstream.event_catalog import ANONYMOUS_USER_ID, SessionState, as_dict, pick_event, pick_next_event
from faker_clickstream.event_constants import channel
from faker_clickstream.ip import ip_list
from faker_clickstream.user_agents import pick_user_agent

TIME_FORMAT = "%d/%m/%Y %H:%M:%S.%f"

# Share of sessions that start with an anonymous user (user_id 0) rather than a recognised one.
ANONYMOUS_SESSION_SHARE = 0.3

# Average pause between consecutive events, in seconds (exponentially distributed, at least 1 second).
MEAN_EVENT_GAP_SECONDS = 40

# Share of sessions that end after their first event.
BOUNCE_RATE = 0.35

# Share of sessions per traffic channel, in the order of event_constants.channel:
# Organic search, Direct, Social media, Referral, Other.
CHANNEL_SHARES = (35, 25, 15, 10, 15)


def pick_weighted_event(rng: random.Random) -> dict:
    """Pick an event by popularity, as a fresh plain dict."""
    return as_dict(pick_event(rng))


def simulate_session(rng: random.Random, start_time: datetime, max_size: int = 25) -> List[dict]:
    """
    Generate the events of one clickstream session.

    Each next event is chosen among the events eligible at that point, favouring what usually follows the
    previous one. The session ends after each event with that event's exit chance (high after CompleteOrder
    or Logout), so most sessions are short; ``max_size`` caps the length.

    :param rng: Random source; every random value in the session comes from it.
    :param start_time: Reference time; event times are offset forwards from it.
    :param max_size: Max number of events in the session (at least 1 event is always generated).
    :return: List of event dicts with keys ip, user_id, user_agent, session_id, event_time,
             event_name, channel, metadata.
    """
    anonymous = rng.random() < ANONYMOUS_SESSION_SHARE
    state = SessionState(ANONYMOUS_USER_ID if anonymous else rng.randint(1, 999999))
    user_agent = pick_user_agent(rng)
    session_id = '%064x' % rng.getrandbits(256)
    ip = rng.choice(ip_list)
    channel_type = rng.choices(channel, weights=CHANNEL_SHARES, k=1)[0]
    elapsed = rng.uniform(1, 60)

    session_events = []
    event = None
    for s in range(max_size):
        if s:
            elapsed += max(1.0, rng.expovariate(1 / MEAN_EVENT_GAP_SECONDS))
        event_time = (start_time + timedelta(seconds=elapsed)).strftime(TIME_FORMAT)

        event = pick_next_event(rng, state, previous=event)
        metadata = event.happen(state, rng)

        session_events.append({
            "ip": ip,
            "user_id": state.user_id,
            "user_agent": user_agent,
            "session_id": session_id,
            "event_time": event_time,
            "event_name": event.name,
            "channel": channel_type,
            "metadata": metadata,
        })
        exit_chance = max(event.exit_chance, BOUNCE_RATE) if s == 0 else event.exit_chance
        if rng.random() < exit_chance:
            break
    return session_events
