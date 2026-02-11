"""Abstract base class for all exporters."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

from state.models import DiscordMessage, ProcessedChunk


class ExporterBase(ABC):
    """Abstract base class for message exporters.

    Subclasses implement the actual file-writing logic.  The public API
    guarantees that the output directory exists and returns the list of
    files that were created.
    """

    @abstractmethod
    def export(
        self,
        chunks: list[ProcessedChunk],
        output_dir: str,
        filename_template: str,
    ) -> list[str]:
        """Export processed chunks to disk.

        Args:
            chunks: Pre-split message chunks with metadata.
            output_dir: Directory to write files into (created if absent).
            filename_template: Template supporting placeholders:
                {server}, {channel}, {date}, {n}

        Returns:
            List of absolute paths for every file that was created.
        """
        pass

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    @staticmethod
    def format_message(msg: DiscordMessage) -> str:
        """Format a single message as ``[YYYY-MM-DD HH:MM] Author: content``.

        This is the canonical plain-text representation shared across
        exporters.  Subclasses may override for richer formatting.
        """
        timestamp_str = msg.timestamp.strftime("%Y-%m-%d %H:%M")
        author_name = msg.author.display_name
        content = msg.content or ""

        parts = [f"[{timestamp_str}] {author_name}: {content}"]

        for att in msg.attachments:
            parts.append(f"  [Attachment: {att.filename}]")

        for embed in msg.embeds:
            embed_parts = []
            if embed.title:
                embed_parts.append(embed.title)
            if embed.description:
                embed_parts.append(embed.description)
            if embed_parts:
                parts.append(f"  [Embed: {' - '.join(embed_parts)}]")

        return "\n".join(parts)

    @staticmethod
    def ensure_dir(output_dir: str) -> None:
        """Create the output directory tree if it does not exist."""
        os.makedirs(output_dir, exist_ok=True)

    @staticmethod
    def resolve_filename(
        template: str,
        chunk: ProcessedChunk,
        extension: str,
    ) -> str:
        """Expand a filename template for a given chunk.

        Supported placeholders: {server}, {channel}, {date}, {n}
        """
        safe_server = _safe_filename(chunk.guild_name or "server")
        safe_channel = _safe_filename(chunk.channel_name or "channel")
        date_str = chunk.time_range[0].strftime("%Y%m%d")
        index_str = str(chunk.chunk_index + 1)

        name = template.format(
            server=safe_server,
            channel=safe_channel,
            date=date_str,
            n=index_str,
        )

        if not name.endswith(f".{extension}"):
            name = f"{name}.{extension}"

        return name


def _safe_filename(name: str) -> str:
    """Strip or replace characters that are unsafe in filenames."""
    forbidden = '<>:"/\\|?*'
    out = []
    for ch in name:
        if ch in forbidden:
            out.append("_")
        else:
            out.append(ch)
    result = "".join(out).strip(". ")
    return result or "unnamed"
