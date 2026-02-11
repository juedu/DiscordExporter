"""Token counting utilities for AI model context management."""

from __future__ import annotations

import tiktoken

from utils.constants import TIKTOKEN_ENCODINGS


class TokenCounter:
    """Counts tokens for text using tiktoken or character approximation.

    Supports multiple AI model families. For models without a tiktoken
    encoding (e.g., Gemini), falls back to a character-based approximation
    of ~4 characters per token.
    """

    def __init__(self, model: str = "claude-3.5-sonnet") -> None:
        self.model = model
        self._encoder: tiktoken.Encoding | None = None
        self._use_approximation = False

        # Resolve encoding name from the model family prefix
        encoding_name = self._resolve_encoding(model)

        if encoding_name is None:
            self._use_approximation = True
        else:
            try:
                self._encoder = tiktoken.get_encoding(encoding_name)
            except Exception:
                self._use_approximation = True

    def _resolve_encoding(self, model: str) -> str | None:
        """Match a model name to its tiktoken encoding.

        Checks TIKTOKEN_ENCODINGS keys as prefixes against the model name.
        Returns the encoding string or None if the model family uses
        character approximation.
        """
        model_lower = model.lower()
        for prefix, encoding in TIKTOKEN_ENCODINGS.items():
            if model_lower.startswith(prefix):
                return encoding
        # Default fallback for unknown models
        return "cl100k_base"

    def count(self, text: str) -> int:
        """Count tokens in a text string.

        Args:
            text: The text to count tokens for.

        Returns:
            Approximate token count.
        """
        if not text:
            return 0

        if self._use_approximation:
            return max(1, len(text) // 4)

        return len(self._encoder.encode(text))

    def count_messages(self, messages: list) -> int:
        """Count total tokens for a list of DiscordMessage objects.

        Each message is formatted as ``[YYYY-MM-DD HH:MM] Author: content``
        before counting so the result reflects the actual export token cost.

        Args:
            messages: List of DiscordMessage instances.

        Returns:
            Total token count across all formatted messages.
        """
        total = 0
        for msg in messages:
            formatted = self.format_message(msg)
            total += self.count(formatted)
        return total

    @staticmethod
    def format_message(msg) -> str:
        """Format a DiscordMessage into its export representation.

        Args:
            msg: A DiscordMessage instance.

        Returns:
            Formatted string ``[YYYY-MM-DD HH:MM] Author: content``.
        """
        timestamp_str = msg.timestamp.strftime("%Y-%m-%d %H:%M")
        author_name = msg.author.display_name
        content = msg.content or ""

        parts = [f"[{timestamp_str}] {author_name}: {content}"]

        # Include attachment references
        for att in msg.attachments:
            parts.append(f"  [Attachment: {att.filename}]")

        # Include embed summaries
        for embed in msg.embeds:
            embed_parts = []
            if embed.title:
                embed_parts.append(embed.title)
            if embed.description:
                embed_parts.append(embed.description)
            if embed_parts:
                parts.append(f"  [Embed: {' - '.join(embed_parts)}]")

        return "\n".join(parts)
