"""Discord REST API wrapper with rate limiting and pagination."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Generator, Optional

import requests

from core.rate_limiter import RateLimiter
from state.models import (
    Attachment,
    Author,
    Channel,
    DiscordMessage,
    Embed,
    Guild,
    TokenType,
)
from utils.constants import (
    CHANNEL_TYPE_CATEGORY,
    DISCORD_API_BASE,
    ENDPOINTS,
    MESSAGES_PER_REQUEST,
    TEXT_CHANNEL_TYPES,
)

logger = logging.getLogger(__name__)


class DiscordAPIError(Exception):
    """Raised when the Discord API returns an error response."""

    def __init__(self, status_code: int, message: str, response: dict | None = None):
        self.status_code = status_code
        self.response = response or {}
        super().__init__(f"Discord API error {status_code}: {message}")


class DiscordClient:
    """Synchronous Discord REST API client.

    Designed to be called from worker threads. Supports both Bot and User
    token authentication and implements automatic rate-limit handling with
    exponential backoff.

    Args:
        token: The Discord authentication token.
        token_type: Whether this is a Bot or User token.
    """

    MAX_RETRIES = 5
    BASE_RETRY_DELAY = 1.0  # seconds

    def __init__(self, token: str, token_type: TokenType) -> None:
        self.token = token
        self.token_type = token_type
        self._session = requests.Session()
        self._rate_limiter = RateLimiter()

        # Build the Authorization header
        if token_type == TokenType.BOT:
            auth_value = f"Bot {token}"
        else:
            auth_value = token

        self._session.headers.update(
            {
                "Authorization": auth_value,
                "Content-Type": "application/json",
                "User-Agent": "DiscordExporter (https://github.com/discordexporter, 1.0)",
            }
        )

    # ------------------------------------------------------------------
    # Internal HTTP helpers
    # ------------------------------------------------------------------

    def _build_url(self, endpoint: str, **kwargs: str) -> str:
        """Build a full API URL from an endpoint template and path params."""
        path = endpoint.format(**kwargs)
        return f"{DISCORD_API_BASE}{path}"

    def _request(
        self,
        method: str,
        url: str,
        params: dict | None = None,
    ) -> dict | list:
        """Execute an HTTP request with rate-limit handling and retries.

        Automatically waits when rate-limited and retries with exponential
        backoff on 429 and 5xx responses.

        Returns:
            Parsed JSON response (dict or list).

        Raises:
            DiscordAPIError: On non-retryable HTTP errors.
            requests.ConnectionError: On network failures after retries.
        """
        last_exception: Exception | None = None

        for attempt in range(self.MAX_RETRIES):
            # Wait if the rate limiter says we should
            self._rate_limiter.wait_if_needed()

            try:
                response = self._session.request(
                    method, url, params=params, timeout=30
                )
            except requests.ConnectionError as exc:
                last_exception = exc
                delay = self.BASE_RETRY_DELAY * (2 ** attempt)
                logger.warning(
                    "Connection error (attempt %d/%d): %s. Retrying in %.1fs.",
                    attempt + 1,
                    self.MAX_RETRIES,
                    exc,
                    delay,
                )
                time.sleep(delay)
                continue

            # Always update the rate limiter from response headers
            self._rate_limiter.update_from_response(response)

            # Success
            if response.status_code in (200, 204):
                if response.status_code == 204:
                    return {}
                return response.json()

            # Rate limited — the rate limiter will handle the wait on next
            # iteration, but we also do an explicit backoff here
            if response.status_code == 429:
                body = response.json() if response.content else {}
                retry_after = body.get("retry_after", 1.0)
                logger.warning(
                    "429 Rate Limited (attempt %d/%d). retry_after=%.2fs",
                    attempt + 1,
                    self.MAX_RETRIES,
                    retry_after,
                )
                time.sleep(float(retry_after))
                continue

            # Server errors — retry with backoff
            if response.status_code >= 500:
                delay = self.BASE_RETRY_DELAY * (2 ** attempt)
                logger.warning(
                    "Server error %d (attempt %d/%d). Retrying in %.1fs.",
                    response.status_code,
                    attempt + 1,
                    self.MAX_RETRIES,
                    delay,
                )
                time.sleep(delay)
                continue

            # Client errors (401, 403, 404, etc.) — not retryable
            try:
                error_body = response.json()
            except Exception:
                error_body = {"message": response.text}

            message = error_body.get("message", response.text)
            raise DiscordAPIError(response.status_code, message, error_body)

        # Exhausted all retries
        if last_exception is not None:
            raise last_exception
        raise DiscordAPIError(
            429, "Rate limited: exhausted all retries."
        )

    def _get(self, url: str, params: dict | None = None) -> dict | list:
        """Convenience wrapper for GET requests."""
        return self._request("GET", url, params=params)

    # ------------------------------------------------------------------
    # Parsing helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _parse_author(data: dict) -> Author:
        """Parse a user/author JSON object into an Author dataclass."""
        avatar_hash = data.get("avatar", "")
        user_id = data.get("id", "")
        if avatar_hash:
            ext = "gif" if avatar_hash.startswith("a_") else "png"
            avatar_url = (
                f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.{ext}"
            )
        else:
            avatar_url = ""

        return Author(
            id=str(user_id),
            name=data.get("username", data.get("global_name", "Unknown")),
            discriminator=data.get("discriminator", "0"),
            is_bot=data.get("bot", False),
            avatar_url=avatar_url,
        )

    @staticmethod
    def _parse_attachment(data: dict) -> Attachment:
        """Parse an attachment JSON object."""
        return Attachment(
            id=str(data.get("id", "")),
            filename=data.get("filename", ""),
            url=data.get("url", ""),
            size=data.get("size", 0),
            content_type=data.get("content_type", ""),
        )

    @staticmethod
    def _parse_embed(data: dict) -> Embed:
        """Parse an embed JSON object."""
        return Embed(
            title=data.get("title", ""),
            description=data.get("description", ""),
            url=data.get("url", ""),
        )

    @staticmethod
    def _parse_timestamp(timestamp_str: str) -> datetime:
        """Parse an ISO 8601 timestamp from Discord into a datetime.

        Discord timestamps may have varying precision and may or may not
        include timezone info. This normalises them to UTC.
        """
        if not timestamp_str:
            return datetime.now(timezone.utc)

        # Remove trailing timezone offset if present to normalise, then parse
        # Python 3.11+ handles the +00:00 fine with fromisoformat
        try:
            dt = datetime.fromisoformat(timestamp_str)
        except ValueError:
            # Fallback for edge-case formats
            timestamp_str = timestamp_str.replace("Z", "+00:00")
            dt = datetime.fromisoformat(timestamp_str)

        # Ensure timezone-aware (UTC)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt

    def _parse_message(self, data: dict) -> DiscordMessage:
        """Parse a raw message JSON object into a DiscordMessage dataclass."""
        author_data = data.get("author", {})
        author = self._parse_author(author_data)

        attachments = [
            self._parse_attachment(a) for a in data.get("attachments", [])
        ]
        embeds = [self._parse_embed(e) for e in data.get("embeds", [])]

        # Determine reply target
        reply_to_id: str | None = None
        referenced = data.get("message_reference")
        if referenced:
            reply_to_id = referenced.get("message_id")

        # System message types: 1=recipient add, 2=recipient remove, 3=call,
        # 6=pin, 7=guild member join, etc.  Type 0 and 19 (reply) are normal.
        msg_type = data.get("type", 0)
        is_system = msg_type not in (0, 19)

        return DiscordMessage(
            id=str(data.get("id", "")),
            author=author,
            content=data.get("content", ""),
            timestamp=self._parse_timestamp(data.get("timestamp", "")),
            channel_id=str(data.get("channel_id", "")),
            attachments=attachments,
            embeds=embeds,
            reply_to_id=reply_to_id,
            is_bot=author.is_bot,
            is_system=is_system,
            is_pinned=data.get("pinned", False),
        )

    def _parse_channel(self, data: dict) -> Channel:
        """Parse a raw channel JSON object into a Channel dataclass."""
        return Channel(
            id=str(data.get("id", "")),
            name=data.get("name", ""),
            type=data.get("type", 0),
            category_id=str(data["parent_id"]) if data.get("parent_id") else None,
            position=data.get("position", 0),
        )

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def validate_token(self) -> dict:
        """Validate the token and return current user information.

        Returns:
            dict with keys: id, username, discriminator, avatar, bot, etc.

        Raises:
            DiscordAPIError: If the token is invalid (401) or other errors.
        """
        url = self._build_url(ENDPOINTS["me"])
        data = self._get(url)
        logger.info(
            "Token validated. User: %s#%s (ID: %s)",
            data.get("username"),
            data.get("discriminator"),
            data.get("id"),
        )
        return data

    def get_guilds(self) -> list[Guild]:
        """Fetch all guilds (servers) the authenticated user belongs to.

        Returns:
            List of Guild dataclass instances (without channels populated).
        """
        url = self._build_url(ENDPOINTS["guilds"])

        all_guilds_data: list[dict] = []
        params: dict = {"limit": 200}

        # Discord paginates guilds with 'after' parameter
        while True:
            batch = self._get(url, params=params)
            if not batch:
                break
            all_guilds_data.extend(batch)
            if len(batch) < 200:
                break
            # Use the last guild's ID for pagination
            params["after"] = batch[-1]["id"]

        guilds: list[Guild] = []
        for g in all_guilds_data:
            icon_hash = g.get("icon", "")
            guild_id = g.get("id", "")
            if icon_hash:
                ext = "gif" if icon_hash.startswith("a_") else "png"
                icon_url = (
                    f"https://cdn.discordapp.com/icons/{guild_id}/{icon_hash}.{ext}"
                )
            else:
                icon_url = ""

            guilds.append(
                Guild(
                    id=str(guild_id),
                    name=g.get("name", "Unknown"),
                    icon_url=icon_url,
                )
            )

        # Sort by ID descending (newer guilds first — snowflake = timestamp)
        guilds.sort(key=lambda g: int(g.id), reverse=True)

        logger.info("Fetched %d guilds.", len(guilds))
        return guilds

    def get_channels(self, guild_id: str) -> list[Channel]:
        """Fetch all channels for a guild, filtering to text-based channels.

        Categories are extracted and their names applied to child channels.

        Args:
            guild_id: The guild (server) ID.

        Returns:
            List of text Channel objects sorted by position, with
            category_name populated.
        """
        url = self._build_url(ENDPOINTS["guild_channels"], guild_id=guild_id)
        raw_channels: list[dict] = self._get(url)

        # First pass: extract categories
        categories: dict[str, str] = {}
        for ch in raw_channels:
            if ch.get("type") == CHANNEL_TYPE_CATEGORY:
                categories[str(ch["id"])] = ch.get("name", "")

        # Second pass: build text channels with category names
        channels: list[Channel] = []
        for ch in raw_channels:
            ch_type = ch.get("type", 0)
            if ch_type not in TEXT_CHANNEL_TYPES:
                continue

            channel = self._parse_channel(ch)
            if channel.category_id and channel.category_id in categories:
                channel.category_name = categories[channel.category_id]

            channels.append(channel)

        # Sort by position for a natural ordering
        channels.sort(key=lambda c: c.position)

        logger.info(
            "Fetched %d text channels for guild %s.", len(channels), guild_id
        )
        return channels

    def get_messages(
        self,
        channel_id: str,
        before: Optional[str] = None,
        after: Optional[str] = None,
        limit: int = MESSAGES_PER_REQUEST,
    ) -> list[DiscordMessage]:
        """Fetch a single page of messages from a channel.

        Args:
            channel_id: The channel to fetch messages from.
            before: Snowflake ID — fetch messages before this message.
            after: Snowflake ID — fetch messages after this message.
            limit: Number of messages to fetch (max 100).

        Returns:
            List of DiscordMessage objects, newest first (Discord's default).
        """
        url = self._build_url(ENDPOINTS["messages"], channel_id=channel_id)
        params: dict = {"limit": min(limit, MESSAGES_PER_REQUEST)}

        if before is not None:
            params["before"] = before
        if after is not None:
            params["after"] = after

        raw_messages: list[dict] = self._get(url, params=params)
        messages = [self._parse_message(m) for m in raw_messages]

        logger.debug(
            "Fetched %d messages from channel %s.", len(messages), channel_id
        )
        return messages

    def get_all_messages(
        self,
        channel_id: str,
        after_date: Optional[datetime] = None,
        before_date: Optional[datetime] = None,
        progress_callback: Optional[callable] = None,
    ) -> Generator[list[DiscordMessage], None, None]:
        """Fetch all messages from a channel, yielding batches.

        Paginates backward through the channel history using the ``before``
        parameter. Each yielded batch contains up to 100 messages in
        chronological order (oldest first within the batch).

        Args:
            channel_id: The channel to fetch from.
            after_date: Only include messages after this datetime (inclusive).
            before_date: Only include messages before this datetime (inclusive).
            progress_callback: Optional callable receiving the total count of
                messages fetched so far. Called once per batch.

        Yields:
            Lists of DiscordMessage objects (up to 100 per batch), ordered
            oldest-first within each batch.
        """
        cursor: str | None = None
        total_fetched = 0

        # If before_date is given, convert to a snowflake for the initial cursor.
        # Discord snowflakes encode a timestamp:
        #   snowflake = (timestamp_ms - DISCORD_EPOCH) << 22
        # We use this to start pagination from the right point.
        if before_date is not None:
            cursor = self._datetime_to_snowflake(before_date)

        while True:
            batch = self.get_messages(
                channel_id,
                before=cursor,
                limit=MESSAGES_PER_REQUEST,
            )

            if not batch:
                break

            # Discord returns messages newest-first; the last element in the
            # list is the oldest, which we use as the next cursor.
            cursor = batch[-1].id

            # Filter by date range if specified
            if after_date is not None:
                filtered = []
                hit_boundary = False
                for msg in batch:
                    if msg.timestamp < after_date:
                        hit_boundary = True
                        continue
                    filtered.append(msg)
                batch = filtered
                if hit_boundary and not batch:
                    # All messages in this batch are before after_date — done
                    break

            if before_date is not None:
                batch = [m for m in batch if m.timestamp <= before_date]

            if not batch:
                # Could happen if all messages in the batch were filtered out
                # but there are still older messages. If we hit the after_date
                # boundary above, we already broke out. This handles the
                # before_date edge case.
                continue

            # Reverse so the yielded batch is oldest-first (chronological)
            batch.reverse()

            total_fetched += len(batch)
            if progress_callback is not None:
                progress_callback(total_fetched)

            yield batch

            # If the original (pre-filter) batch was smaller than the limit
            # we've reached the beginning of the channel
            # (Note: we check the cursor-based fetch, not the filtered batch)

            # Check if we've hit the after_date boundary
            if after_date is not None:
                oldest_in_batch = batch[0].timestamp
                if oldest_in_batch <= after_date:
                    break

        logger.info(
            "Finished fetching channel %s. Total messages: %d",
            channel_id,
            total_fetched,
        )

    # ------------------------------------------------------------------
    # Utility methods
    # ------------------------------------------------------------------

    DISCORD_EPOCH = 1420070400000  # ms since Unix epoch (2015-01-01T00:00:00Z)

    @classmethod
    def _datetime_to_snowflake(cls, dt: datetime) -> str:
        """Convert a datetime to a Discord snowflake string.

        This produces a synthetic snowflake that can be used with the
        ``before`` / ``after`` query parameters to scope message fetches
        to a time range.
        """
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        timestamp_ms = int(dt.timestamp() * 1000)
        snowflake = (timestamp_ms - cls.DISCORD_EPOCH) << 22
        return str(snowflake)

    @classmethod
    def _snowflake_to_datetime(cls, snowflake: str) -> datetime:
        """Convert a Discord snowflake to a UTC datetime."""
        timestamp_ms = (int(snowflake) >> 22) + cls.DISCORD_EPOCH
        return datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)

    def close(self) -> None:
        """Close the underlying HTTP session."""
        self._session.close()

    def __enter__(self) -> "DiscordClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
