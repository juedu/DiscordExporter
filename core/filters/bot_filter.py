"""Filter for removing bot messages while optionally preserving RP bots."""

from state.models import DiscordMessage, BotFilterConfig
from core.filters.base import FilterBase
from utils.constants import KNOWN_RP_BOT_IDS


class BotFilter(FilterBase):
    """Filters messages authored by bots.

    When ``keep_rp_bots`` is enabled, messages from well-known roleplay
    proxy bots (Tupperbox, PluralKit) are preserved.
    """

    def __init__(self, config: BotFilterConfig) -> None:
        self._config = config

    @property
    def name(self) -> str:
        return "Bot Filter"

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Remove bot messages, optionally keeping RP bot messages.

        Args:
            messages: Input messages.

        Returns:
            Messages with bot messages removed (unless exempted).
        """
        if not self._config.enabled:
            return messages

        filtered: list[DiscordMessage] = []

        for msg in messages:
            # Not a bot -> always keep
            if not msg.author.is_bot:
                filtered.append(msg)
                continue

            # Bot message — check if it should be kept
            if self._config.keep_rp_bots and msg.author.id in KNOWN_RP_BOT_IDS:
                filtered.append(msg)
                continue

            # Bot message, not exempt -> skip it

        return filtered
