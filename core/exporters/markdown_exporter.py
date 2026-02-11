"""Markdown exporter -- produces .md files with rich formatting."""

from __future__ import annotations

import os

from state.models import DiscordMessage, ProcessedChunk, ExportFormat
from core.exporters.base import ExporterBase


class MarkdownExporter(ExporterBase):
    """Export message chunks as Markdown files.

    Uses headers for metadata, bold author names, and inline timestamps
    for a readable, structured output.
    """

    def export(
        self,
        chunks: list[ProcessedChunk],
        output_dir: str,
        filename_template: str,
    ) -> list[str]:
        """Write each chunk as a .md file.

        Args:
            chunks: Pre-split message chunks.
            output_dir: Target directory.
            filename_template: Template with {server}, {channel}, {date}, {n}.

        Returns:
            List of created file paths.
        """
        self.ensure_dir(output_dir)
        created: list[str] = []

        for chunk in chunks:
            filename = self.resolve_filename(filename_template, chunk, "md")
            filepath = os.path.join(output_dir, filename)

            content = self._render_chunk(chunk)

            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(content)

            created.append(os.path.abspath(filepath))

        return created

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _render_chunk(self, chunk: ProcessedChunk) -> str:
        """Render a full chunk as a Markdown document."""
        lines: list[str] = []

        # Header
        lines.append(f"# #{chunk.channel_name} - {chunk.guild_name}")
        lines.append("")
        lines.append(
            f"**Period:** {chunk.time_range[0].strftime('%Y-%m-%d %H:%M')}"
            f" ~ {chunk.time_range[1].strftime('%Y-%m-%d %H:%M')}"
        )
        lines.append(
            f"**Chunk:** {chunk.chunk_index + 1}/{chunk.total_chunks}"
            f" | **Messages:** {chunk.message_count}"
        )
        lines.append(f"**Participants:** {', '.join(sorted(chunk.participants))}")
        lines.append("")
        lines.append("---")
        lines.append("")

        # Messages
        for msg in chunk.messages:
            lines.append(self._format_md_message(msg))
            lines.append("")  # blank line between messages

        lines.append("---")
        lines.append(
            f"*Chunk {chunk.chunk_index + 1} of {chunk.total_chunks}*"
        )
        lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _format_md_message(msg: DiscordMessage) -> str:
        """Format a single message in Markdown style."""
        timestamp_str = msg.timestamp.strftime("%Y-%m-%d %H:%M")
        author_name = msg.author.display_name
        content = msg.content or ""

        parts: list[str] = []
        parts.append(f"`{timestamp_str}` **{author_name}:** {content}")

        for att in msg.attachments:
            parts.append(f"> *Attachment:* [{att.filename}]({att.url})")

        for embed in msg.embeds:
            embed_parts = []
            if embed.title:
                embed_parts.append(f"**{embed.title}**")
            if embed.description:
                embed_parts.append(embed.description)
            if embed_parts:
                embed_text = " - ".join(embed_parts)
                if embed.url:
                    parts.append(f"> *Embed:* [{embed_text}]({embed.url})")
                else:
                    parts.append(f"> *Embed:* {embed_text}")

        return "\n".join(parts)
