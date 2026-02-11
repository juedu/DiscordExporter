"""Filter messages by content patterns and bot commands."""

import re
from typing import Optional

from state.models import DiscordMessage, ContentFilterConfig, FilterAction
from core.filters.base import FilterBase
from utils.constants import DEFAULT_BOT_COMMAND_PATTERNS


class ContentFilter(FilterBase):
    """Filters messages based on regex patterns applied to content.

    Supports two modes via ``FilterAction``:
      - INCLUDE: keep *only* messages whose content matches a pattern.
      - EXCLUDE: remove messages whose content matches a pattern.

    When ``remove_commands`` is enabled, common bot command prefixes
    (``!``, ``/``, ``$``, ``.``, ``-``) are also filtered out regardless
    of the user-defined patterns.
    """

    def __init__(self, config: ContentFilterConfig) -> None:
        self._config = config
        self._compiled_patterns: Optional[list[re.Pattern[str]]] = None
        self._compiled_commands: Optional[list[re.Pattern[str]]] = None

    @property
    def name(self) -> str:
        return "Content Filter"

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_patterns(self) -> list[re.Pattern[str]]:
        """Lazily compile user-defined content patterns."""
        if self._compiled_patterns is None:
            self._compiled_patterns = [
                re.compile(p, re.IGNORECASE) for p in self._config.patterns
            ]
        return self._compiled_patterns

    def _ensure_commands(self) -> list[re.Pattern[str]]:
        """Lazily compile bot command patterns."""
        if self._compiled_commands is None:
            self._compiled_commands = [
                re.compile(p) for p in DEFAULT_BOT_COMMAND_PATTERNS
            ]
        return self._compiled_commands

    def _matches_pattern(self, content: str) -> bool:
        """Return True if content matches any user-defined pattern."""
        for pat in self._ensure_patterns():
            if pat.search(content):
                return True
        return False

    def _is_bot_command(self, content: str) -> bool:
        """Return True if content looks like a bot command."""
        for pat in self._ensure_commands():
            if pat.match(content):
                return True
        return False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Apply content-based filtering.

        Bot command removal is applied first (if enabled), then
        user-defined patterns are evaluated.

        Args:
            messages: Input messages.

        Returns:
            Filtered message list.
        """
        if not self._config.enabled:
            return messages

        has_patterns = bool(self._config.patterns)
        remove_cmds = self._config.remove_commands

        # Nothing to do
        if not has_patterns and not remove_cmds:
            return messages

        filtered: list[DiscordMessage] = []

        for msg in messages:
            content = msg.content or ""

            # --- Bot command removal (always acts as exclude) ---
            if remove_cmds and content and self._is_bot_command(content):
                continue

            # --- User-defined pattern filtering ---
            if has_patterns and content:
                matched = self._matches_pattern(content)

                if self._config.action == FilterAction.INCLUDE:
                    if not matched:
                        continue
                else:  # EXCLUDE
                    if matched:
                        continue

            filtered.append(msg)

        return filtered
