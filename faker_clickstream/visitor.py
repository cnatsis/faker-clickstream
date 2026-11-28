"""
Visitor: the person (well, browser) behind one or more sessions. Keeps what survives between sessions:
a stable ``visitor_id`` cookie, the device, the usual IP address, the user id once they have logged in,
and their orders.
"""
from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from faker_clickstream.event_catalog import ANONYMOUS_USER_ID
from faker_clickstream.ip import ip_list
from faker_clickstream.profile import Profile
from faker_clickstream.user_agents import pick_user_agent, platform_of

# Inactivity after which analytics tools start a new session; a visitor can't begin a new session sooner.
SESSION_TIMEOUT = timedelta(minutes=30)

# Chance a returning visitor shows up from their usual IP (phones roam between networks more).
SAME_IP_CHANCE = {'mobile': 0.6, 'other': 0.85}


@dataclass
class Visitor:
    visitor_id: str
    user_id: int  # 0 until the visitor logs in for the first time
    user_agent: str
    ip: str  # usual IP address
    orders: list[int] = field(default_factory=list)
    sessions: int = 0
    last_event_at: datetime | None = None  # time of their latest event, across sessions

    @property
    def platform(self) -> str:
        return platform_of(self.user_agent)

    def can_start_session(self, moment: datetime) -> bool:
        """A new session needs the previous one to have timed out."""
        return self.last_event_at is None or moment >= self.last_event_at + SESSION_TIMEOUT


def random_uuid(rng: random.Random) -> str:
    return str(uuid.UUID(int=rng.getrandbits(128), version=4))


def new_visitor(rng: random.Random, profile: Profile, moment: datetime | None = None) -> Visitor:
    """A first-time visitor, with a browser current at ``moment`` (default: now)."""
    anonymous = rng.random() < profile.anonymous_share
    return Visitor(
        visitor_id=random_uuid(rng),
        user_id=ANONYMOUS_USER_ID if anonymous else rng.randint(1, 999999),
        user_agent=pick_user_agent(rng, profile.device_shares, moment),
        ip=rng.choice(ip_list),
    )


def session_ip(rng: random.Random, visitor: Visitor) -> str:
    """The IP for the visitor's next session: their usual one, or another network."""
    if visitor.sessions == 0:
        return visitor.ip
    same_ip = SAME_IP_CHANCE['mobile' if 'Mobile' in visitor.user_agent else 'other']
    return visitor.ip if rng.random() < same_ip else rng.choice(ip_list)
