"""Smart message chunking for AI-optimized export."""

from __future__ import annotations

from datetime import datetime

from state.models import DiscordMessage, ProcessedChunk, ChunkStrategy
from core.tokenizer.counter import TokenCounter
from utils.constants import CONVERSATION_GAP_SECONDS, CHUNK_OVERLAP_TOKENS


class SmartChunker:
    """Splits a list of Discord messages into token-bounded chunks.

    Supports three strategies:
      - SMART: Respects conversation boundaries (time gaps > 30 min) and
        avoids splitting mid-conversation where possible.
      - FIXED: Splits at exact token boundaries.
      - TIME_BASED: Splits whenever there is a conversation gap.
    """

    def __init__(
        self,
        counter: TokenCounter,
        max_tokens: int = 4000,
        strategy: ChunkStrategy = ChunkStrategy.SMART,
    ) -> None:
        self.counter = counter
        self.max_tokens = max_tokens
        self.strategy = strategy

    def chunk(self, messages: list[DiscordMessage]) -> list[ProcessedChunk]:
        """Split messages into processed chunks.

        Args:
            messages: Chronologically sorted list of messages.

        Returns:
            List of ProcessedChunk with metadata filled in.
        """
        if not messages:
            return []

        if self.strategy == ChunkStrategy.FIXED:
            raw_chunks = self._chunk_fixed(messages)
        elif self.strategy == ChunkStrategy.TIME_BASED:
            raw_chunks = self._chunk_time_based(messages)
        else:
            raw_chunks = self._chunk_smart(messages)

        # Build ProcessedChunk objects with metadata
        total = len(raw_chunks)
        result: list[ProcessedChunk] = []
        for idx, chunk_msgs in enumerate(raw_chunks):
            if not chunk_msgs:
                continue
            result.append(self._build_chunk(chunk_msgs, idx, total))

        # Correct total_chunks after filtering empty chunks
        for chunk in result:
            chunk.total_chunks = len(result)
            chunk.chunk_index = result.index(chunk)

        return result

    # ------------------------------------------------------------------
    # Strategy implementations
    # ------------------------------------------------------------------

    def _chunk_fixed(self, messages: list[DiscordMessage]) -> list[list[DiscordMessage]]:
        """Split at exact token boundaries."""
        chunks: list[list[DiscordMessage]] = []
        current: list[DiscordMessage] = []
        current_tokens = 0

        for msg in messages:
            msg_tokens = self.counter.count(self.counter.format_message(msg))

            # If a single message exceeds the limit, it goes in its own chunk
            if msg_tokens > self.max_tokens:
                if current:
                    chunks.append(current)
                chunks.append([msg])
                current = []
                current_tokens = 0
                continue

            if current_tokens + msg_tokens > self.max_tokens:
                chunks.append(current)
                current = []
                current_tokens = 0

            current.append(msg)
            current_tokens += msg_tokens

        if current:
            chunks.append(current)

        return chunks

    def _chunk_time_based(self, messages: list[DiscordMessage]) -> list[list[DiscordMessage]]:
        """Split at conversation gaps (silence > CONVERSATION_GAP_SECONDS).

        If a conversation segment exceeds max_tokens, it is sub-split using
        fixed chunking so the token limit is always respected.
        """
        segments: list[list[DiscordMessage]] = []
        current: list[DiscordMessage] = [messages[0]]

        for i in range(1, len(messages)):
            gap = (messages[i].timestamp - messages[i - 1].timestamp).total_seconds()
            if gap >= CONVERSATION_GAP_SECONDS:
                segments.append(current)
                current = []
            current.append(messages[i])

        if current:
            segments.append(current)

        # Enforce token limit within each time-based segment
        chunks: list[list[DiscordMessage]] = []
        for segment in segments:
            seg_tokens = self.counter.count_messages(segment)
            if seg_tokens <= self.max_tokens:
                chunks.append(segment)
            else:
                chunks.extend(self._chunk_fixed(segment))

        return chunks

    def _chunk_smart(self, messages: list[DiscordMessage]) -> list[list[DiscordMessage]]:
        """Conversation-aware chunking.

        1. Identify natural break points (time gaps > 30 min).
        2. Group messages between break points into conversation segments.
        3. Pack segments into chunks that respect the token limit.
        4. If a single segment exceeds the limit, sub-split at the best
           available interior gap (or fall back to fixed splitting).
        """
        # Step 1: Identify conversation segments by time gaps
        segments: list[list[DiscordMessage]] = []
        current_segment: list[DiscordMessage] = [messages[0]]

        for i in range(1, len(messages)):
            gap = (messages[i].timestamp - messages[i - 1].timestamp).total_seconds()
            if gap >= CONVERSATION_GAP_SECONDS:
                segments.append(current_segment)
                current_segment = []
            current_segment.append(messages[i])

        if current_segment:
            segments.append(current_segment)

        # Step 2: Pack segments into chunks respecting token limits
        chunks: list[list[DiscordMessage]] = []
        current_chunk: list[DiscordMessage] = []
        current_tokens = 0

        for segment in segments:
            seg_tokens = self.counter.count_messages(segment)

            # Segment itself exceeds max tokens -- sub-split it
            if seg_tokens > self.max_tokens:
                if current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = []
                    current_tokens = 0
                chunks.extend(self._subsplit_segment(segment))
                continue

            # Adding this segment would exceed the limit
            if current_tokens + seg_tokens > self.max_tokens:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = list(segment)
                current_tokens = seg_tokens
            else:
                current_chunk.extend(segment)
                current_tokens += seg_tokens

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _subsplit_segment(self, segment: list[DiscordMessage]) -> list[list[DiscordMessage]]:
        """Split an oversized conversation segment at interior gaps.

        Finds the largest time gaps within the segment and tries to split
        there first. Falls back to fixed splitting if no good gaps exist.
        """
        if len(segment) <= 1:
            return [segment]

        # Collect interior gaps: (gap_seconds, index_after_gap)
        gaps: list[tuple[float, int]] = []
        for i in range(1, len(segment)):
            gap = (segment[i].timestamp - segment[i - 1].timestamp).total_seconds()
            gaps.append((gap, i))

        # Sort by gap size descending to prefer bigger breaks
        gaps.sort(key=lambda g: g[0], reverse=True)

        # Try splitting at the largest gap
        for gap_seconds, split_idx in gaps:
            left = segment[:split_idx]
            right = segment[split_idx:]
            left_tokens = self.counter.count_messages(left)
            right_tokens = self.counter.count_messages(right)

            if left_tokens <= self.max_tokens and right_tokens <= self.max_tokens:
                return [left, right]

            # If one side fits, recurse on the other
            if left_tokens <= self.max_tokens:
                return [left] + self._subsplit_segment(right)
            if right_tokens <= self.max_tokens:
                return self._subsplit_segment(left) + [right]

        # No good gap found -- fall back to fixed splitting
        return self._chunk_fixed(segment)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _build_chunk(
        self,
        messages: list[DiscordMessage],
        index: int,
        total: int,
    ) -> ProcessedChunk:
        """Construct a ProcessedChunk with computed metadata."""
        participants: set[str] = set()
        for msg in messages:
            participants.add(msg.author.display_name)

        token_count = self.counter.count_messages(messages)
        time_start = messages[0].timestamp
        time_end = messages[-1].timestamp

        channel_name = messages[0].channel_name if messages else ""
        guild_name = messages[0].guild_name if messages else ""

        return ProcessedChunk(
            messages=messages,
            token_count=token_count,
            time_range=(time_start, time_end),
            participants=participants,
            channel_name=channel_name,
            guild_name=guild_name,
            chunk_index=index,
            total_chunks=total,
        )
