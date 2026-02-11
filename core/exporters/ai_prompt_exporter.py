"""AI-optimized prompt exporter -- the crown jewel of the export pipeline.

Generates minimal-overhead, token-efficient prompt files designed to be
pasted directly into AI model context windows.  Also produces a master
``_index.txt`` that catalogues every chunk for easy navigation.
"""

from __future__ import annotations

import os

from state.models import DiscordMessage, ProcessedChunk, ExportFormat
from core.exporters.base import ExporterBase


class AIPromptExporter(ExporterBase):
    """Export message chunks as AI-ready prompt files.

    Each chunk file follows this structure::

        --- DISCORD LOG EXPORT ---
        Channel: #{channel} | Server: {server}
        Period: {start_date} ~ {end_date}
        Chunk: {n}/{total} | Tokens: ~{count} ({model})
        Participants: {participant_list}
        ---

        [2024-03-15 14:23] Author: Message content here
        [2024-03-15 14:24] Author2: Another message

        --- END CHUNK {n}/{total} ---

    Additionally generates a ``_index.txt`` master file listing all chunks
    with metadata summaries.
    """

    def __init__(self, model: str = "claude-3.5-sonnet") -> None:
        self.model = model

    def export(
        self,
        chunks: list[ProcessedChunk],
        output_dir: str,
        filename_template: str,
    ) -> list[str]:
        """Write each chunk as a prompt-optimized .txt file plus an index.

        Args:
            chunks: Pre-split message chunks.
            output_dir: Target directory.
            filename_template: Template with {server}, {channel}, {date}, {n}.

        Returns:
            List of created file paths (chunk files + index file).
        """
        self.ensure_dir(output_dir)
        created: list[str] = []
        index_entries: list[str] = []

        for chunk in chunks:
            filename = self.resolve_filename(filename_template, chunk, "txt")
            filepath = os.path.join(output_dir, filename)

            content = self._render_chunk(chunk)

            with open(filepath, "w", encoding="utf-8") as fh:
                fh.write(content)

            abs_path = os.path.abspath(filepath)
            created.append(abs_path)

            # Build index entry for this chunk
            index_entries.append(self._build_index_entry(chunk, filename))

        # Write master index
        if chunks:
            index_path = self._write_index(
                chunks, index_entries, output_dir, filename_template,
            )
            created.append(index_path)

        return created

    # ------------------------------------------------------------------
    # Chunk rendering
    # ------------------------------------------------------------------

    def _render_chunk(self, chunk: ProcessedChunk) -> str:
        """Render a single chunk in AI-optimized prompt format."""
        n = chunk.chunk_index + 1
        total = chunk.total_chunks
        start = chunk.time_range[0].strftime("%Y-%m-%d %H:%M")
        end = chunk.time_range[1].strftime("%Y-%m-%d %H:%M")
        participants = ", ".join(sorted(chunk.participants))

        lines: list[str] = []

        # Header -- minimal token overhead
        lines.append("--- DISCORD LOG EXPORT ---")
        lines.append(
            f"Channel: #{chunk.channel_name} | Server: {chunk.guild_name}"
        )
        lines.append(f"Period: {start} ~ {end}")
        lines.append(
            f"Chunk: {n}/{total} | Tokens: ~{chunk.token_count} ({self.model})"
        )
        lines.append(f"Participants: {participants}")
        lines.append("---")
        lines.append("")

        # Message body
        for msg in chunk.messages:
            lines.append(self.format_message(msg))

        lines.append("")
        lines.append(f"--- END CHUNK {n}/{total} ---")
        lines.append("")

        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Index file
    # ------------------------------------------------------------------

    @staticmethod
    def _build_index_entry(chunk: ProcessedChunk, filename: str) -> str:
        """Create a concise index line for a chunk."""
        n = chunk.chunk_index + 1
        total = chunk.total_chunks
        start = chunk.time_range[0].strftime("%Y-%m-%d %H:%M")
        end = chunk.time_range[1].strftime("%Y-%m-%d %H:%M")
        participants = ", ".join(sorted(chunk.participants))

        return (
            f"  [{n}/{total}] {filename}\n"
            f"    Period: {start} ~ {end}\n"
            f"    Messages: {chunk.message_count} | "
            f"Tokens: ~{chunk.token_count}\n"
            f"    Participants: {participants}"
        )

    def _write_index(
        self,
        chunks: list[ProcessedChunk],
        entries: list[str],
        output_dir: str,
        filename_template: str,
    ) -> str:
        """Write the master _index.txt catalogue."""
        first = chunks[0]
        total_messages = sum(c.message_count for c in chunks)
        total_tokens = sum(c.token_count for c in chunks)

        # Collect all unique participants across chunks
        all_participants: set[str] = set()
        for chunk in chunks:
            all_participants.update(chunk.participants)

        # Determine overall time range
        overall_start = min(c.time_range[0] for c in chunks)
        overall_end = max(c.time_range[1] for c in chunks)

        lines: list[str] = []
        lines.append("=== DISCORD LOG EXPORT INDEX ===")
        lines.append(
            f"Server: {first.guild_name} | Channel: #{first.channel_name}"
        )
        lines.append(
            f"Period: {overall_start.strftime('%Y-%m-%d %H:%M')}"
            f" ~ {overall_end.strftime('%Y-%m-%d %H:%M')}"
        )
        lines.append(f"Total Chunks: {len(chunks)}")
        lines.append(f"Total Messages: {total_messages}")
        lines.append(f"Total Tokens: ~{total_tokens} ({self.model})")
        lines.append(f"Participants: {', '.join(sorted(all_participants))}")
        lines.append("")
        lines.append("--- CHUNKS ---")
        lines.append("")

        for entry in entries:
            lines.append(entry)
            lines.append("")

        lines.append("=== END INDEX ===")
        lines.append("")

        index_filepath = os.path.join(output_dir, "_index.txt")
        with open(index_filepath, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))

        return os.path.abspath(index_filepath)
