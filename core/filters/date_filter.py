"""Filter messages by date range."""

from state.models import DiscordMessage, DateFilterConfig
from core.filters.base import FilterBase


class DateFilter(FilterBase):
    """Filters messages to a specific date range.

    Either or both of ``date_from`` and ``date_to`` may be set.
    Boundaries are inclusive on both ends.
    """

    def __init__(self, config: DateFilterConfig) -> None:
        self._config = config

    @property
    def name(self) -> str:
        return "Date Filter"

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Keep only messages within the configured date range.

        Args:
            messages: Input messages.

        Returns:
            Messages whose timestamps fall within [date_from, date_to].
        """
        if not self._config.enabled:
            return messages

        date_from = self._config.date_from
        date_to = self._config.date_to

        # Nothing to filter if neither bound is set
        if date_from is None and date_to is None:
            return messages

        filtered: list[DiscordMessage] = []

        for msg in messages:
            ts = msg.timestamp

            if date_from is not None and ts < date_from:
                continue

            if date_to is not None and ts > date_to:
                continue

            filtered.append(msg)

        return filtered
