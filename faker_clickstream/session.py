"""
Session simulation: turns a random source, a start time and a Profile into one session's clickstream events.

Everything random is drawn from the ``rng`` argument and every timestamp is offset from ``start_time``,
so the same seed, start time and profile always produce the same session. Event rules live in the Event
catalog (``event_catalog.py``); this module only runs them.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from faker_clickstream.event_catalog import SessionState, as_dict, pick_event, pick_next_event
from faker_clickstream.profile import Profile, as_utc, resolve_profile
from faker_clickstream.visitor import Visitor, new_visitor, random_uuid, session_ip


def pick_weighted_event(rng: random.Random) -> dict:
    """Pick an event by popularity, as a fresh plain dict."""
    return as_dict(pick_event(rng))


def simulate_session(rng: random.Random, start_time: datetime, max_size: int = 25,
                     profile: Profile | str | None = None, visitor: Visitor | None = None) -> list[dict]:
    """
    Generate the events of one clickstream session, with event times formatted per the profile.

    Each next event is chosen among the events eligible at that point, favouring what usually follows the
    previous one. The session ends after each event with that event's exit chance (high after CompleteOrder
    or Logout), so most sessions are short; ``max_size`` caps the length.

    :param rng: Random source; every random value in the session comes from it.
    :param start_time: Time of the first event. Naive datetimes are treated as UTC.
    :param max_size: Max number of events in the session (at least 1 event is always generated).
    :param profile: A Profile, a preset name ("realistic", "demo"), or None for "realistic".
    :param visitor: Who the session belongs to; a new visitor if None. Updated in place (user id after
                    a first login, orders), so passing the same visitor again continues their history.
    :return: List of event dicts with keys ip, user_id, user_agent, session_id, event_time, event_name,
             channel, metadata, event_id, visitor_id.
    """
    profile = resolve_profile(profile)
    return [format_event(e, profile) for e in generate_session(rng, start_time, max_size, profile, visitor)]


def generate_session(rng: random.Random, start_time: datetime, max_size: int, profile: Profile,
                     visitor: Visitor | None = None) -> list[dict]:
    """Like ``simulate_session``, but ``event_time`` stays a timezone-aware datetime."""
    visitor = visitor or new_visitor(rng, profile, start_time)
    state = SessionState(visitor, profile)
    session_id = '%064x' % rng.getrandbits(256)
    ip = session_ip(rng, visitor)
    channels = profile.channel_shares
    channel_type = rng.choices(list(channels), weights=list(channels.values()), k=1)[0]
    visitor.sessions += 1

    moment = as_utc(start_time)
    session_events = []
    event = None
    for s in range(max_size):
        event = pick_next_event(rng, state, previous=event, catalog=profile.catalog)
        if s:
            mean_gap = event.mean_gap_seconds * profile.gap_scale
            moment += timedelta(seconds=max(1.0, rng.expovariate(1 / mean_gap)) if mean_gap else 1.0)
        metadata = event.happen(state, rng)

        session_events.append({
            "ip": ip,
            "user_id": state.user_id,
            "user_agent": visitor.user_agent,
            "session_id": session_id,
            "event_time": moment,
            "event_name": event.name,
            "channel": channel_type,
            "metadata": metadata,
            "event_id": random_uuid(rng),
            "visitor_id": visitor.visitor_id,
        })
        exit_chance = max(event.exit_chance, profile.bounce_rate) if s == 0 else event.exit_chance
        if rng.random() < exit_chance:
            break
    visitor.last_event_at = moment
    return session_events


def format_event(event: dict, profile: Profile) -> dict:
    return {**event, "event_time": profile.format_time(event["event_time"])}
