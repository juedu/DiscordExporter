"""Rate limiter for Discord API requests."""

import time
import threading
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Tracks Discord API rate limit headers and enforces waiting periods.

    Thread-safe implementation that reads X-RateLimit-Remaining and
    Retry-After headers from responses and sleeps when necessary.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._remaining: int | None = None
        self._reset_at: float = 0.0
        self._retry_after: float = 0.0
        self._global_retry_after: float = 0.0
        self._consecutive_429s: int = 0
        self._max_backoff: float = 60.0

    def update_from_response(self, response) -> None:
        """Update rate limit state from a response's headers.

        Args:
            response: A requests.Response object with rate limit headers.
        """
        with self._lock:
            headers = response.headers

            # Track remaining requests in the current window
            remaining = headers.get("X-RateLimit-Remaining")
            if remaining is not None:
                self._remaining = int(remaining)

            # Track when the current window resets (absolute timestamp)
            reset = headers.get("X-RateLimit-Reset")
            if reset is not None:
                self._reset_at = float(reset)

            # Handle 429 rate limit responses
            if response.status_code == 429:
                self._consecutive_429s += 1
                retry_after = headers.get("Retry-After")
                if retry_after is not None:
                    wait_seconds = float(retry_after)
                else:
                    # Fallback: exponential backoff if no Retry-After header
                    wait_seconds = min(
                        2 ** self._consecutive_429s,
                        self._max_backoff,
                    )

                is_global = headers.get("X-RateLimit-Global", "").lower() == "true"
                if is_global:
                    self._global_retry_after = time.time() + wait_seconds
                    logger.warning(
                        "Global rate limit hit. Waiting %.2f seconds.", wait_seconds
                    )
                else:
                    self._retry_after = time.time() + wait_seconds
                    logger.warning(
                        "Rate limit hit. Waiting %.2f seconds.", wait_seconds
                    )
            else:
                # Reset consecutive 429 counter on success
                self._consecutive_429s = 0

    def wait_if_needed(self) -> None:
        """Block the calling thread if a rate limit requires waiting.

        Checks three conditions in order:
        1. Global rate limit retry-after
        2. Per-route retry-after (from a prior 429)
        3. Remaining requests exhausted in the current window
        """
        with self._lock:
            now = time.time()

            # 1. Global rate limit
            if self._global_retry_after > now:
                wait = self._global_retry_after - now
                logger.debug("Global rate limit: sleeping %.2fs", wait)
                self._lock.release()
                try:
                    time.sleep(wait)
                finally:
                    self._lock.acquire()
                return

            # 2. Per-route retry-after from a previous 429
            if self._retry_after > now:
                wait = self._retry_after - now
                logger.debug("Route rate limit: sleeping %.2fs", wait)
                self._lock.release()
                try:
                    time.sleep(wait)
                finally:
                    self._lock.acquire()
                return

            # 3. Remaining requests exhausted — wait until reset
            if self._remaining is not None and self._remaining <= 1:
                if self._reset_at > now:
                    wait = self._reset_at - now + 0.25  # small buffer
                    logger.debug(
                        "Rate limit bucket exhausted: sleeping %.2fs", wait
                    )
                    self._lock.release()
                    try:
                        time.sleep(wait)
                    finally:
                        self._lock.acquire()
                    # Optimistically reset so the next caller doesn't also sleep
                    self._remaining = None

    @property
    def is_rate_limited(self) -> bool:
        """Check whether a rate limit is currently active."""
        with self._lock:
            now = time.time()
            return (
                self._global_retry_after > now
                or self._retry_after > now
                or (
                    self._remaining is not None
                    and self._remaining <= 1
                    and self._reset_at > now
                )
            )
