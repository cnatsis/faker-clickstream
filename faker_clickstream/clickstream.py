from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterator

from faker.providers import BaseProvider

from faker_clickstream.event_constants import events
from faker_clickstream.profile import Profile, resolve_profile
from faker_clickstream.session import pick_weighted_event, simulate_session
from faker_clickstream.stream import generate_stream
from faker_clickstream.user_agents import pick_user_agent


class ClickstreamProvider(BaseProvider):
    """
        A Provider for clickstream related test data.

        All randomness comes from the Faker generator, so ``Faker.seed()`` / ``fake.seed_instance()``
        make the output reproducible. Pass ``start_time`` to also fix the event timestamps, and
        ``profile`` (a ``Profile`` or a preset name such as ``"demo"``) to tune behaviour.

        >>> from faker import Faker
        >>> from faker_clickstream import ClickstreamProvider
        >>> fake = Faker()
        >>> fake.add_provider(ClickstreamProvider)
        >>> fake.session_clickstream()
        >>> for event in fake.clickstream_events(n_sessions=100): ...
    """

    def user_agent(self, at: datetime | None = None):
        """
        Generate random user agent.

        :param at: Date the browser versions should be current for. Defaults to now.
        :return: User agent string
        """
        return pick_user_agent(self.generator.random, moment=at)

    def event(self):
        """
        Generate random event type name for e-commerce site.

        :return: Event type string
        """
        return self.generator.random.choice(events)

    def weighted_event(self):
        """
        Generate a random event object according to popularity weight. Higher popularity increases the
        chances of occurrence.

        :return: Event object (JSON)
        """
        return pick_weighted_event(self.generator.random)

    def session_clickstream(self, rand_session_max_size: int = 25, start_time: datetime | None = None,
                            profile: Profile | str | None = None) -> list[dict]:
        """
        Generate the events of one session.

        :param rand_session_max_size: Max number of events in the session. Defaults to 25.
        :param start_time: Time of the first event. Defaults to now (UTC); naive datetimes are taken as UTC.
        :param profile: A Profile or preset name ("realistic", the default, or "demo").
        :return: List of session events
        """
        return simulate_session(self.generator.random, start_time or datetime.now(timezone.utc),
                                rand_session_max_size, resolve_profile(profile))

    def clickstream_events(self, n_sessions: int | None = None, start_time: datetime | None = None,
                           profile: Profile | str | None = None,
                           rand_session_max_size: int = 25) -> Iterator[dict]:
        """
        Generate a time-ordered stream of events from many overlapping sessions, including returning visitors.

        :param n_sessions: Number of sessions; None (default) streams forever, so slice or break out of it.
        :param start_time: Stream start. Defaults to now (UTC); naive datetimes are taken as UTC.
        :param profile: A Profile or preset name; sets arrival rate, daily cycle, returning visitors, etc.
        :param rand_session_max_size: Max number of events per session.
        :return: Iterator of events in event-time order
        """
        return generate_stream(self.generator.random, start_time or datetime.now(timezone.utc),
                               resolve_profile(profile), n_sessions, rand_session_max_size)
