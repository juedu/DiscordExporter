"""Data models for application state."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


# === Enums ===

class TokenType(Enum):
    BOT = "bot"
    USER = "user"


class SourceMode(Enum):
    API = "api"
    IMPORT = "import"


class ExportFormat(Enum):
    JSON = "json"
    TXT = "txt"
    MARKDOWN = "md"
    AI_PROMPT = "ai_prompt"


class ChunkStrategy(Enum):
    SMART = "smart"            # Conversation-aware splitting
    FIXED = "fixed"            # Fixed token count
    TIME_BASED = "time_based"  # Split at conversation gaps


class OOCAction(Enum):
    REMOVE = "remove"          # Delete OOC lines
    SEPARATE = "separate"      # Export to separate file
    TAG = "tag"                # Mark but keep


class FilterAction(Enum):
    INCLUDE = "include"        # Keep only matching
    EXCLUDE = "exclude"        # Remove matching


# === Discord Data Models ===

@dataclass
class Author:
    id: str
    name: str
    discriminator: str = "0"
    is_bot: bool = False
    avatar_url: str = ""

    @property
    def display_name(self) -> str:
        if self.discriminator and self.discriminator != "0":
            return f"{self.name}#{self.discriminator}"
        return self.name


@dataclass
class Attachment:
    id: str
    filename: str
    url: str
    size: int = 0
    content_type: str = ""


@dataclass
class Embed:
    title: str = ""
    description: str = ""
    url: str = ""


@dataclass
class Channel:
    id: str
    name: str
    type: int = 0
    category_id: Optional[str] = None
    category_name: str = ""
    position: int = 0


@dataclass
class Guild:
    id: str
    name: str
    icon_url: str = ""
    channels: list[Channel] = field(default_factory=list)
    categories: dict[str, str] = field(default_factory=dict)  # id -> name


@dataclass
class DiscordMessage:
    id: str
    author: Author
    content: str
    timestamp: datetime
    channel_id: str = ""
    channel_name: str = ""
    guild_name: str = ""
    attachments: list[Attachment] = field(default_factory=list)
    embeds: list[Embed] = field(default_factory=list)
    reply_to_id: Optional[str] = None
    is_bot: bool = False
    is_system: bool = False
    is_pinned: bool = False

    @property
    def is_command(self) -> bool:
        """Check if message looks like a bot command."""
        if not self.content:
            return False
        return self.content[0] in "!/.$-" and len(self.content) > 1


# === Processed Data Models ===

@dataclass
class ProcessedChunk:
    messages: list[DiscordMessage]
    token_count: int
    time_range: tuple[datetime, datetime]
    participants: set[str]
    channel_name: str = ""
    guild_name: str = ""
    chunk_index: int = 0
    total_chunks: int = 0

    @property
    def message_count(self) -> int:
        return len(self.messages)


# === State Models ===

@dataclass
class ConnectionState:
    source_mode: SourceMode = SourceMode.API
    token_type: TokenType = TokenType.BOT
    token: str = ""
    is_connected: bool = False
    user_name: str = ""
    user_id: str = ""
    guild_count: int = 0
    error_message: str = ""


@dataclass
class SourceState:
    available_guilds: list[Guild] = field(default_factory=list)
    selected_channel_ids: set[str] = field(default_factory=set)
    imported_files: list[ImportedFile] = field(default_factory=list)
    estimated_messages: int = 0


@dataclass
class ImportedFile:
    path: str
    filename: str
    size_bytes: int = 0
    channel_count: int = 0
    message_count: int = 0
    messages: list[DiscordMessage] = field(default_factory=list)


@dataclass
class BotFilterConfig:
    enabled: bool = True
    action: FilterAction = FilterAction.EXCLUDE
    keep_rp_bots: bool = True  # Keep Tupperbox, PluralKit


@dataclass
class OOCFilterConfig:
    enabled: bool = True
    action: OOCAction = OOCAction.REMOVE
    patterns: list[str] = field(default_factory=lambda: [
        r"^\(\(.*\)\)$",
        r"^//\s",
        r"^\[OOC\]",
        r"^OOC:\s",
    ])


@dataclass
class DateFilterConfig:
    enabled: bool = False
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None


@dataclass
class UserFilterConfig:
    enabled: bool = False
    action: FilterAction = FilterAction.EXCLUDE
    user_ids: set[str] = field(default_factory=set)
    user_names: list[str] = field(default_factory=list)


@dataclass
class ContentFilterConfig:
    enabled: bool = False
    action: FilterAction = FilterAction.EXCLUDE
    patterns: list[str] = field(default_factory=list)
    remove_commands: bool = True


@dataclass
class TRPGFilterConfig:
    enabled: bool = False
    system_patterns: list[str] = field(default_factory=list)  # Patterns to remove
    rp_protection_patterns: list[str] = field(default_factory=list)  # Patterns to always keep
    line_level: bool = True  # Filter at line level (not whole message)
    remove_empty_messages: bool = True  # Remove messages left empty after line filtering


@dataclass
class FilterState:
    profile_name: str = "Default"
    bot_filter: BotFilterConfig = field(default_factory=BotFilterConfig)
    ooc_filter: OOCFilterConfig = field(default_factory=OOCFilterConfig)
    date_filter: DateFilterConfig = field(default_factory=DateFilterConfig)
    user_filter: UserFilterConfig = field(default_factory=UserFilterConfig)
    content_filter: ContentFilterConfig = field(default_factory=ContentFilterConfig)
    trpg_filter: TRPGFilterConfig = field(default_factory=TRPGFilterConfig)


@dataclass
class ExportState:
    format: ExportFormat = ExportFormat.AI_PROMPT
    target_model: str = "claude-3.5-sonnet"
    token_limit: int = 4000
    chunk_strategy: ChunkStrategy = ChunkStrategy.SMART
    count_tokens: bool = True
    add_chunk_headers: bool = True
    preserve_context: bool = True
    output_dir: str = ""
    filename_template: str = "export_{server}_{channel}_{n}"
    include_metadata: bool = True


@dataclass
class ProgressState:
    is_running: bool = False
    is_cancelled: bool = False
    progress_percent: float = 0.0
    current_operation: str = ""
    log_lines: list[str] = field(default_factory=list)
    total_messages: int = 0
    processed_messages: int = 0
    exported_files: list[str] = field(default_factory=list)
