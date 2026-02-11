"""TRPG system message filter with line-level filtering.

VTT bots (Foundry VTT, Roll20, etc.) often send messages containing both
game system output (damage rolls, status effects, XP) and RP content
(dialogue, actions) in the same message.  This filter works at the LINE
level: it examines each line within a message, removes lines that match
system patterns, and preserves lines that contain RP content.
"""

import re
from dataclasses import replace
from typing import Optional

from state.models import DiscordMessage, TRPGFilterConfig
from core.filters.base import FilterBase
from utils.constants import DEFAULT_TRPG_SYSTEM_PATTERNS, TRPG_RP_PROTECTION_PATTERNS


class TRPGSystemFilter(FilterBase):
    """Filters TRPG system/mechanic lines while preserving RP content.

    When ``line_level`` is True (default), each line in a message is
    evaluated independently.  Lines matching a system pattern are removed
    unless they also match an RP-protection pattern (e.g. contain quoted
    dialogue).  If all lines in a message are removed, the message itself
    is dropped (when ``remove_empty_messages`` is True).
    """

    def __init__(self, config: TRPGFilterConfig) -> None:
        self._config = config
        self._system_re: Optional[list[re.Pattern[str]]] = None
        self._rp_re: Optional[list[re.Pattern[str]]] = None

    @property
    def name(self) -> str:
        return "TRPG System Filter"

    # ------------------------------------------------------------------
    # Lazy-compiled patterns
    # ------------------------------------------------------------------

    def _get_system_patterns(self) -> list[re.Pattern[str]]:
        if self._system_re is None:
            sources = self._config.system_patterns or DEFAULT_TRPG_SYSTEM_PATTERNS
            self._system_re = []
            for p in sources:
                try:
                    self._system_re.append(re.compile(p, re.IGNORECASE))
                except re.error:
                    pass  # skip invalid regex
        return self._system_re

    def _get_rp_patterns(self) -> list[re.Pattern[str]]:
        if self._rp_re is None:
            sources = self._config.rp_protection_patterns or TRPG_RP_PROTECTION_PATTERNS
            self._rp_re = []
            for p in sources:
                try:
                    self._rp_re.append(re.compile(p, re.IGNORECASE))
                except re.error:
                    pass
        return self._rp_re

    # ------------------------------------------------------------------
    # Line-level checks
    # ------------------------------------------------------------------

    def _is_system_line(self, line: str) -> bool:
        """Return True if *line* matches any system pattern."""
        stripped = line.strip()
        if not stripped:
            return False  # keep blank lines (they're formatting)
        for pat in self._get_system_patterns():
            if pat.search(stripped):
                return True
        return False

    def _is_rp_line(self, line: str) -> bool:
        """Return True if *line* contains RP content that should be kept."""
        stripped = line.strip()
        if not stripped:
            return False
        for pat in self._get_rp_patterns():
            if pat.search(stripped):
                return True
        return False

    def _filter_lines(self, content: str) -> str:
        """Filter individual lines in *content*, return cleaned text."""
        lines = content.split("\n")
        kept: list[str] = []

        for line in lines:
            # RP-protected lines are always kept
            if self._is_rp_line(line):
                kept.append(line)
                continue

            # System lines are removed
            if self._is_system_line(line):
                continue

            # Default: keep the line
            kept.append(line)

        # Strip leading/trailing blank lines from the result
        result = "\n".join(kept).strip()
        return result

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        if not self._config.enabled:
            return messages

        if not self._config.line_level:
            # Whole-message mode: remove entire message if any system pattern matches
            return [
                msg for msg in messages
                if not self._is_system_line(msg.content or "")
            ]

        # Line-level filtering
        filtered: list[DiscordMessage] = []

        for msg in messages:
            content = msg.content or ""
            if not content.strip():
                filtered.append(msg)
                continue

            new_content = self._filter_lines(content)

            if not new_content and self._config.remove_empty_messages:
                continue  # all lines removed → drop message

            if new_content != content:
                # Create a new message with modified content
                msg = DiscordMessage(
                    id=msg.id,
                    author=msg.author,
                    content=new_content,
                    timestamp=msg.timestamp,
                    channel_id=msg.channel_id,
                    channel_name=msg.channel_name,
                    guild_name=msg.guild_name,
                    attachments=msg.attachments,
                    embeds=msg.embeds,
                    reply_to_id=msg.reply_to_id,
                    is_bot=msg.is_bot,
                    is_system=msg.is_system,
                    is_pinned=msg.is_pinned,
                )

            filtered.append(msg)

        return filtered
