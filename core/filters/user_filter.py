"""Filter messages by user identity."""

from state.models import DiscordMessage, UserFilterConfig, FilterAction
from core.filters.base import FilterBase


class UserFilter(FilterBase):
    """Filters messages based on author user ID or username.

    Supports two modes via ``FilterAction``:
      - INCLUDE: keep *only* messages from the specified users.
      - EXCLUDE: remove messages from the specified users.

    Matching is performed against both ``author.id`` (exact) and
    ``author.name`` (case-insensitive).
    """

    def __init__(self, config: UserFilterConfig) -> None:
        self._config = config

    @property
    def name(self) -> str:
        return "User Filter"

    def _matches_user(self, msg: DiscordMessage) -> bool:
        """Return True if the message author matches any configured user."""
        # Check by user ID (exact match)
        if msg.author.id in self._config.user_ids:
            return True

        # Check by username (case-insensitive)
        author_lower = msg.author.name.lower()
        for uname in self._config.user_names:
            if uname.lower() == author_lower:
                return True

        return False

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Apply user-based filtering.

        Args:
            messages: Input messages.

        Returns:
            Filtered message list according to the configured action.
        """
        if not self._config.enabled:
            return messages

        # Nothing to match against
        if not self._config.user_ids and not self._config.user_names:
            return messages

        filtered: list[DiscordMessage] = []

        for msg in messages:
            matched = self._matches_user(msg)

            if self._config.action == FilterAction.INCLUDE:
                # Keep only matching users
                if matched:
                    filtered.append(msg)
            else:
                # Exclude matching users
                if not matched:
                    filtered.append(msg)

        return filtered
