"""JSON exporter -- writes chunks as structured JSON files."""

from __future__ import annotations

import json
import os

from state.models import DiscordMessage, ProcessedChunk, ExportFormat
from core.exporters.base import ExporterBase


class JSONExporter(ExporterBase):
    """Export message chunks as JSON with full message data and metadata."""

    def export(
        self,
        chunks: list[ProcessedChunk],
        output_dir: str,
        filename_template: str,
    ) -> list[str]:
        """Write each chunk as a .json file.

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
            filename = self.resolve_filename(filename_template, chunk, "json")
            filepath = os.path.join(output_dir, filename)

            data = self._chunk_to_dict(chunk)

            with open(filepath, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2, default=str)

            created.append(os.path.abspath(filepath))

        return created

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _message_to_dict(msg: DiscordMessage) -> dict:
        """Serialize a single DiscordMessage to a plain dict."""
        return {
            "id": msg.id,
            "timestamp": msg.timestamp.isoformat(),
            "author": {
                "id": msg.author.id,
                "name": msg.author.display_name,
                "is_bot": msg.author.is_bot,
            },
            "content": msg.content,
            "attachments": [
                {
                    "id": att.id,
                    "filename": att.filename,
                    "url": att.url,
                    "size": att.size,
                    "content_type": att.content_type,
                }
                for att in msg.attachments
            ],
            "embeds": [
                {
                    "title": emb.title,
                    "description": emb.description,
                    "url": emb.url,
                }
                for emb in msg.embeds
            ],
            "reply_to_id": msg.reply_to_id,
            "is_pinned": msg.is_pinned,
        }

    def _chunk_to_dict(self, chunk: ProcessedChunk) -> dict:
        """Build the top-level JSON structure for a chunk."""
        return {
            "metadata": {
                "server": chunk.guild_name,
                "channel": chunk.channel_name,
                "chunk_index": chunk.chunk_index,
                "total_chunks": chunk.total_chunks,
                "token_count": chunk.token_count,
                "message_count": chunk.message_count,
                "participants": sorted(chunk.participants),
                "time_range": {
                    "start": chunk.time_range[0].isoformat(),
                    "end": chunk.time_range[1].isoformat(),
                },
            },
            "messages": [
                self._message_to_dict(msg) for msg in chunk.messages
            ],
        }
