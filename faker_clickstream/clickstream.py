from datetime import datetime
from typing import Optional

from faker.providers import BaseProvider

from faker_clickstream.event_constants import events
from faker_clickstream.session import pick_weighted_event, simulate_session
from faker_clickstream.user_agents import pick_user_agent


class ClickstreamProvider(BaseProvider):
    """
        A Provider for clickstream related test data.

        All randomness comes from the Faker generator, so ``Faker.seed()`` / ``fake.seed_instance()``
        make the output reproducible. Pass ``start_time`` to ``session_clickstream`` to also fix the
        event timestamps.

        >>> from faker import Faker
        >>> from faker_clickstream import ClickstreamProvider
        >>> fake = Faker()
        >>> fake.add_provider(ClickstreamProvider)
        >>> fake.session_clickstream()
    """

    def user_agent(self):
        """
        Generate random user agent.

        :return: User agent string
        """
        return pick_user_agent(self.generator.random)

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

    def session_clickstream(self, rand_session_max_size: int = 25, start_time: Optional[datetime] = None):
        """
        Generate session clickstream events.

        :param rand_session_max_size: Max number of possible events in session. Defaults to 25.
        :param start_time: Reference time for event timestamps. Defaults to now.
        :return: List of session events
        """
        if start_time is None:
            start_time = datetime.now()
        return simulate_session(self.generator.random, start_time, rand_session_max_size)
