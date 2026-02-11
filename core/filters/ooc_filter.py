"""Filter for Out-of-Character (OOC) messages."""

import re
from typing import Optional

from state.models import DiscordMessage, OOCFilterConfig, OOCAction
from core.filters.base import FilterBase


class OOCFilter(FilterBase):
    """Detects and handles Out-of-Character messages.

    Supports two actions:
      - REMOVE: drop messages whose content matches any OOC pattern.
      - TAG:    prepend an ``[OOC]`` marker to matching messages but keep them.

    The ``SEPARATE`` action defined in the enum is not handled here; it
    requires an export-level concern (writing to a second file).  Messages
    flagged for separation are kept as-is so a downstream exporter can
    split them.
    """

    # Marker prepended when action is TAG
    OOC_TAG = "[OOC] "

    def __init__(self, config: OOCFilterConfig) -> None:
        self._config = config
        self._compiled: Optional[list[re.Pattern[str]]] = None

    @property
    def name(self) -> str:
        return "OOC Filter"

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_compiled(self) -> list[re.Pattern[str]]:
        """Lazily compile regex patterns once."""
        if self._compiled is None:
            self._compiled = [
                re.compile(p, re.IGNORECASE) for p in self._config.patterns
            ]
        return self._compiled

    def _is_ooc(self, content: str) -> bool:
        """Return True if *any* line in *content* matches an OOC pattern."""
        patterns = self._ensure_compiled()
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            for pat in patterns:
                if pat.search(stripped):
                    return True
        return False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Apply OOC filtering to the message list.

        Args:
            messages: Input messages.

        Returns:
            Filtered (or tagged) message list depending on the
            configured action.
        """
        if not self._config.enabled:
            return messages

        if not self._config.patterns:
            return messages

        action = self._config.action
        filtered: list[DiscordMessage] = []

        for msg in messages:
            if not msg.content:
                filtered.append(msg)
                continue

            if not self._is_ooc(msg.content):
                filtered.append(msg)
                continue

            # Message matched OOC pattern
            if action == OOCAction.REMOVE:
                # Drop the message entirely
                continue

            if action == OOCAction.TAG:
                # Prepend the tag if not already present
                if not msg.content.startswith(self.OOC_TAG):
                    msg.content = f"{self.OOC_TAG}{msg.content}"
                filtered.append(msg)
                continue

            # SEPARATE or any future action: keep message unchanged
            filtered.append(msg)

        return filtered
