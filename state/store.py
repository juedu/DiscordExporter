"""Observable application state store with subscriber pattern."""

from __future__ import annotations
from typing import Callable
from state.models import (
    ConnectionState, SourceState, FilterState,
    ExportState, ProgressState,
)


class AppState:
    """Central observable state store.

    Components subscribe to state paths and get notified on changes.
    All notifications should be dispatched on the main thread.
    """

    def __init__(self):
        self.connection = ConnectionState()
        self.source = SourceState()
        self.filters = FilterState()
        self.export = ExportState()
        self.progress = ProgressState()
        self._observers: dict[str, list[Callable]] = {}

    def subscribe(self, state_path: str, callback: Callable) -> None:
        """Subscribe to state changes.

        Args:
            state_path: Dot-separated path like 'connection' or '*' for all.
            callback: Function to call when state changes.
        """
        if state_path not in self._observers:
            self._observers[state_path] = []
        self._observers[state_path].append(callback)

    def unsubscribe(self, state_path: str, callback: Callable) -> None:
        """Remove a subscription."""
        if state_path in self._observers:
            self._observers[state_path] = [
                cb for cb in self._observers[state_path] if cb != callback
            ]

    def notify(self, state_path: str) -> None:
        """Notify all observers of a state change.

        Notifies both exact path subscribers and wildcard subscribers.
        """
        for callback in self._observers.get(state_path, []):
            try:
                callback()
            except Exception:
                pass

        for callback in self._observers.get("*", []):
            try:
                callback()
            except Exception:
                pass

    def add_log(self, message: str) -> None:
        """Add a log message and notify progress subscribers."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.progress.log_lines.append(f"[{timestamp}] {message}")
        self.notify("progress")

    def set_progress(self, percent: float, operation: str = "") -> None:
        """Update progress and notify."""
        self.progress.progress_percent = min(100.0, max(0.0, percent))
        if operation:
            self.progress.current_operation = operation
        self.notify("progress")

    def reset_progress(self) -> None:
        """Reset progress state for a new operation."""
        self.progress.is_running = False
        self.progress.is_cancelled = False
        self.progress.progress_percent = 0.0
        self.progress.current_operation = ""
        self.progress.total_messages = 0
        self.progress.processed_messages = 0
        self.progress.exported_files.clear()
        self.notify("progress")
