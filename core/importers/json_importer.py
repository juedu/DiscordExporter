"""DiscordChatExporter JSON file importer."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from core.importers.base import ImporterBase
from state.models import DiscordMessage, Author, Attachment, Embed


class JSONImporter(ImporterBase):
    """Import messages from DiscordChatExporter JSON exports."""

    @property
    def supported_extensions(self) -> list[str]:
        return [".json"]

    def can_import(self, file_path: str) -> bool:
        path = Path(file_path)
        if path.suffix.lower() != ".json":
            return False
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return isinstance(data, dict) and ("messages" in data or "guild" in data)
        except (json.JSONDecodeError, OSError):
            return False

    def get_channel_info(self, file_path: str) -> dict:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        channel_name = data.get("channel", {}).get("name", "unknown")
        guild_name = data.get("guild", {}).get("name", "unknown")
        message_count = len(data.get("messages", []))

        return {
            "channel_name": channel_name,
            "guild_name": guild_name,
            "message_count": message_count,
        }

    def import_file(self, file_path: str) -> list[DiscordMessage]:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        guild_name = data.get("guild", {}).get("name", "")
        channel_info = data.get("channel", {})
        channel_id = str(channel_info.get("id", ""))
        channel_name = channel_info.get("name", "")

        messages = []
        for msg_data in data.get("messages", []):
            msg = self._parse_message(msg_data, guild_name, channel_id, channel_name)
            if msg is not None:
                messages.append(msg)

        messages.sort(key=lambda m: m.timestamp)
        return messages

    def _parse_message(
        self, data: dict[str, Any],
        guild_name: str, channel_id: str, channel_name: str,
    ) -> DiscordMessage | None:
        try:
            author_data = data.get("author", {})
            author = Author(
                id=str(author_data.get("id", "")),
                name=author_data.get("name", author_data.get("nickname", "Unknown")),
                discriminator=str(author_data.get("discriminator", "0")),
                is_bot=author_data.get("isBot", False),
                avatar_url=author_data.get("avatarUrl", ""),
            )

            timestamp = self._parse_timestamp(data.get("timestamp", ""))
            if timestamp is None:
                return None

            attachments = [
                Attachment(
                    id=str(a.get("id", "")),
                    filename=a.get("fileName", a.get("filename", "")),
                    url=a.get("url", ""),
                    size=a.get("fileSizeBytes", a.get("size", 0)),
                )
                for a in data.get("attachments", [])
            ]

            embeds = [
                Embed(
                    title=e.get("title", ""),
                    description=e.get("description", ""),
                    url=e.get("url", ""),
                )
                for e in data.get("embeds", [])
            ]

            reply_to = None
            ref = data.get("reference", {})
            if ref:
                reply_to = str(ref.get("messageId", "")) or None

            return DiscordMessage(
                id=str(data.get("id", "")),
                author=author,
                content=data.get("content", ""),
                timestamp=timestamp,
                channel_id=channel_id,
                channel_name=channel_name,
                guild_name=guild_name,
                attachments=attachments,
                embeds=embeds,
                reply_to_id=reply_to,
                is_bot=author.is_bot,
                is_system=data.get("type", "Default") != "Default",
                is_pinned=data.get("isPinned", False),
            )
        except (KeyError, TypeError, ValueError):
            return None

    def _parse_timestamp(self, ts_str: str) -> datetime | None:
        if not ts_str:
            return None
        # DiscordChatExporter uses various ISO formats
        for fmt in (
            "%Y-%m-%dT%H:%M:%S.%f%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
        ):
            try:
                dt = datetime.strptime(ts_str, fmt)
                # Convert to naive UTC for consistency
                if dt.tzinfo is not None:
                    dt = dt.replace(tzinfo=None)
                return dt
            except ValueError:
                continue
        # Try fromisoformat as fallback
        try:
            dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            return dt.replace(tzinfo=None)
        except ValueError:
            return None
