"""
Profile: every tunable knob of the simulation in one immutable object, so users can change behaviour
without editing package files.

    >>> from faker_clickstream import Profile, EventTuning
    >>> fake.session_clickstream(profile="demo")                       # a preset by name
    >>> fake.session_clickstream(profile=Profile(bounce_rate=0.5))     # override a few knobs
    >>> busy = Profile(events={"AddToCart": EventTuning(popularity=40)}, time_format="epoch_millis")
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import cached_property
from types import MappingProxyType
from typing import Mapping

from faker_clickstream.event_catalog import BY_NAME, CATALOG, EventDefinition
from faker_clickstream.event_constants import channel as CHANNELS
from faker_clickstream.user_agents import DEFAULT_DEVICE_SHARES

LEGACY_TIME_FORMAT = "%d/%m/%Y %H:%M:%S.%f"
NAMED_TIME_FORMATS = ('iso', 'epoch_millis', 'datetime', 'legacy')


def _frozen(mapping: Mapping) -> Mapping:
    return MappingProxyType(dict(mapping))


@dataclass(frozen=True)
class EventTuning:
    """Overrides for one Event definition. ``None`` keeps the catalog's value."""
    popularity: float | None = None
    exit_chance: float | None = None
    mean_gap_seconds: float | None = None
    followed_by: Mapping[str, float] | None = None  # replaces the event's boosts for the next event


@dataclass(frozen=True)
class Profile:
    """Tunable behaviour of the simulation. Shares and chances are probabilities from 0 to 1."""

    # --- sessions ---
    bounce_rate: float = 0.35  # share of sessions that end after their first event
    anonymous_share: float = 0.3  # share of new visitors without a user id until they log in
    search_to_cart_share: float = 0.7  # chance AddToCart adds the product last searched for
    lowercase_query_share: float = 0.4  # chance a search query is typed in lowercase
    device_affinity: float = 1.0  # how strongly a visitor's device steers brand choice; 0 = not at all
    gap_scale: float = 1.0  # multiplies every event's mean gap; 2 = visitors take twice as long
    channel_shares: Mapping[str, float] = field(default_factory=lambda: _frozen(
        {'Organic search': 35, 'Direct': 25, 'Social media': 15, 'Referral': 10, 'Other': 15}))
    device_shares: Mapping[str, float] = field(default_factory=lambda: _frozen(DEFAULT_DEVICE_SHARES))
    events: Mapping[str, EventTuning] = field(default_factory=lambda: _frozen({}))

    # --- output ---
    time_format: str = 'iso'  # 'iso', 'epoch_millis', 'datetime', 'legacy' or a strftime pattern

    # --- streams (clickstream_events) ---
    sessions_per_hour: float = 600  # average arrival rate over a day
    daily_cycle: bool = True  # quiet nights, busy evenings
    returning_visitor_share: float = 0.4  # chance a new session belongs to a visitor seen before
    max_visitors: int = 10_000  # visitors remembered for returning sessions

    def __post_init__(self):
        for name in ('bounce_rate', 'anonymous_share', 'search_to_cart_share', 'lowercase_query_share',
                     'returning_visitor_share'):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f'{name} must be between 0 and 1, got {getattr(self, name)!r}')
        for name in ('device_affinity', 'gap_scale'):
            if getattr(self, name) < 0:
                raise ValueError(f'{name} must not be negative')
        if self.sessions_per_hour <= 0 or self.max_visitors < 1:
            raise ValueError('sessions_per_hour must be positive and max_visitors at least 1')
        _check_shares('channel_shares', self.channel_shares, CHANNELS)
        _check_shares('device_shares', self.device_shares, DEFAULT_DEVICE_SHARES)
        for event, tuning in self.events.items():
            if event not in BY_NAME:
                raise ValueError(f'unknown event {event!r} in events; known: {", ".join(BY_NAME)}')
            if tuning.popularity is not None and tuning.popularity < 0:
                raise ValueError(f'{event}: popularity must not be negative')
            if tuning.exit_chance is not None and not 0 <= tuning.exit_chance <= 1:
                raise ValueError(f'{event}: exit_chance must be between 0 and 1')
            if tuning.mean_gap_seconds is not None and tuning.mean_gap_seconds <= 0:
                raise ValueError(f'{event}: mean_gap_seconds must be positive')
            for following in (tuning.followed_by or {}):
                if following not in BY_NAME:
                    raise ValueError(f'{event}: unknown event {following!r} in followed_by')
        if self.time_format not in NAMED_TIME_FORMATS and '%' not in self.time_format:
            raise ValueError(f'time_format must be one of {NAMED_TIME_FORMATS} or a strftime pattern')
        # Freeze mappings passed in as plain dicts
        for name in ('channel_shares', 'device_shares', 'events'):
            object.__setattr__(self, name, _frozen(getattr(self, name)))

    def replace(self, **changes) -> Profile:
        """A copy with some knobs changed: ``profile.replace(bounce_rate=0.5)``."""
        return dataclasses.replace(self, **changes)

    @cached_property
    def catalog(self) -> tuple[EventDefinition, ...]:
        """The Event catalog with this profile's event overrides applied."""
        return tuple(_tune(e, self.events.get(e.name)) for e in CATALOG)

    def format_time(self, moment: datetime):
        """Render an event time in this profile's ``time_format``."""
        if self.time_format == 'iso':
            return moment.isoformat(timespec='microseconds')
        if self.time_format == 'epoch_millis':
            return round(moment.timestamp() * 1000)
        if self.time_format == 'datetime':
            return moment
        if self.time_format == 'legacy':
            return moment.strftime(LEGACY_TIME_FORMAT)
        return moment.strftime(self.time_format)


def _check_shares(name: str, shares: Mapping[str, float], allowed) -> None:
    unknown = set(shares) - set(allowed)
    if unknown:
        raise ValueError(f'{name}: unknown keys {sorted(unknown)}; allowed: {list(allowed)}')
    if any(v < 0 for v in shares.values()) or not any(shares.values()):
        raise ValueError(f'{name}: shares must be non-negative and not all zero')


def _tune(definition: EventDefinition, tuning: EventTuning | None) -> EventDefinition:
    if tuning is None:
        return definition
    changes = {k: v for k, v in dataclasses.asdict(tuning).items() if v is not None}
    if 'followed_by' in changes:
        changes['followed_by'] = _frozen(changes['followed_by'])
    return dataclasses.replace(definition, **changes)


REALISTIC = Profile()

# More of everything interesting: fewer bounces, more carts and orders. Handy for demos and tests of
# downstream pipelines that need plenty of orders.
DEMO = Profile(
    bounce_rate=0.1,
    events={
        'AddToCart': EventTuning(popularity=45),
        'Search': EventTuning(exit_chance=0.06),
        'Checkout': EventTuning(exit_chance=0.08),
        'CheckoutAsGuest': EventTuning(exit_chance=0.08),
    },
)

PRESETS: Mapping[str, Profile] = MappingProxyType({'realistic': REALISTIC, 'demo': DEMO})


def resolve_profile(profile: Profile | str | None) -> Profile:
    """Accept a Profile, a preset name, or None (the realistic preset)."""
    if profile is None:
        return REALISTIC
    if isinstance(profile, Profile):
        return profile
    try:
        return PRESETS[profile]
    except KeyError:
        raise ValueError(f'unknown profile {profile!r}; presets: {", ".join(PRESETS)}') from None


def as_utc(moment: datetime) -> datetime:
    """Treat naive datetimes as UTC, so epoch output doesn't depend on the machine's timezone."""
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment
