"""Plain-text exporter -- one .txt file per chunk."""

from __future__ import annotations

import os

from state.models import ProcessedChunk, ExportFormat
from core.exporters.base import ExporterBase


class TxtExporter(ExporterBase):
    """Export message chunks as plain text files.

    Each message is rendered as ``[YYYY-MM-DD HH:MM] Author: content``.
    """

    def export(
        self,
        chunks: list[ProcessedChunk],
        output_dir: str,
        filename_template: str,
    ) -> list[str]:
        """Write each chunk as a .txt file.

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
            filename = self.resolve_filename(filename_template, chunk, "txt")
            filepath = os.path.join(output_dir, filename)

            lines: list[str] = []

            # Optional header
            lines.append(f"Server: {chunk.guild_name}")
            lines.append(f"Channel: #{chunk.channel_name}")
            lines.append(
                f"Period: {chunk.time_range[0].strftime('%Y-%m-%d %H:%M')}"
                f" ~ {chunk.time_range[1].strftime('%Y-%m-%d %H:%M')}"
            )
            lines.append(
                f"Chunk: {chunk.chunk_index + 1}/{chunk.total_chunks}"
                f" | Messages: {chunk.message_count}"
            )
            lines.append(f"Participants: {', '.join(sorted(chunk.participants))}")
            lines.append("")  # blank separator

            for msg in chunk.messages:
                lines.append(self.format_message(msg))

            lines.append("")  # trailing newline

            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write("\n".join(lines))

            created.append(os.path.abspath(filepath))

        return created
