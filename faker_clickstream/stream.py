"""
Event stream: many concurrent sessions merged into one time-ordered feed of events, the way a clickstream
pipeline would receive them.

Sessions arrive at random (a Poisson process) at ``profile.sessions_per_hour`` on average, following a
daily cycle when ``profile.daily_cycle`` is on. A share of sessions belongs to visitors seen earlier in
the stream, who keep their visitor id, device, usual IP, user id and orders.
"""
from __future__ import annotations

import heapq
import itertools
import random
from datetime import datetime, timedelta
from typing import Iterator

from faker_clickstream.profile import Profile, as_utc
from faker_clickstream.session import format_event, generate_session
from faker_clickstream.visitor import Visitor, new_visitor

# Relative traffic per hour of day (of the stream's clock, UTC unless start_time says otherwise):
# quiet overnight, building through the day, peaking in the evening. Averages to 1.
_HOURLY = (0.35, 0.25, 0.18, 0.15, 0.15, 0.2, 0.35, 0.55, 0.75, 0.9, 1.0, 1.05,
           1.1, 1.05, 1.0, 1.0, 1.05, 1.15, 1.3, 1.45, 1.5, 1.35, 1.0, 0.6)
DAILY_CYCLE = tuple(h * 24 / sum(_HOURLY) for h in _HOURLY)


def generate_stream(rng: random.Random, start_time: datetime, profile: Profile,
                    n_sessions: int | None = None, max_size: int = 25) -> Iterator[dict]:
    """
    Yield events from many overlapping sessions in event-time order.

    :param n_sessions: Number of sessions to generate; None streams forever.
    """
    arrivals = _arrival_times(rng, as_utc(start_time), profile)
    visitors: list[Visitor] = []
    pending: list[tuple[datetime, int, dict]] = []  # heap of not yet emitted events
    tiebreak = itertools.count()
    produced = 0
    next_arrival = next(arrivals)

    while True:
        more_sessions = n_sessions is None or produced < n_sessions
        if more_sessions and (not pending or next_arrival <= pending[0][0]):
            visitor = _session_visitor(rng, profile, visitors, next_arrival)
            for event in generate_session(rng, next_arrival, max_size, profile, visitor):
                heapq.heappush(pending, (event['event_time'], next(tiebreak), event))
            produced += 1
            next_arrival = next(arrivals)
        elif pending:
            yield format_event(heapq.heappop(pending)[2], profile)
        else:
            return


def _arrival_times(rng: random.Random, start: datetime, profile: Profile) -> Iterator[datetime]:
    """Session start times: a Poisson process, thinned by the daily cycle."""
    peak = max(DAILY_CYCLE) if profile.daily_cycle else 1.0
    rate_per_second = profile.sessions_per_hour * peak / 3600
    moment = start
    while True:
        moment += timedelta(seconds=rng.expovariate(rate_per_second))
        if not profile.daily_cycle or rng.random() < DAILY_CYCLE[moment.hour] / peak:
            yield moment


def _session_visitor(rng: random.Random, profile: Profile, visitors: list[Visitor], moment: datetime) -> Visitor:
    if visitors and rng.random() < profile.returning_visitor_share:
        # A few tries to find someone whose previous session has timed out; else a newcomer arrives.
        for _ in range(5):
            candidate = rng.choice(visitors)
            if candidate.can_start_session(moment):
                return candidate
    visitor = new_visitor(rng, profile, moment)
    if len(visitors) < profile.max_visitors:
        visitors.append(visitor)
    else:
        visitors[rng.randrange(len(visitors))] = visitor  # forget someone to make room
    return visitor
