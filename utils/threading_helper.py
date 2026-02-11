"""Thread helper for bridging worker threads to tkinter main thread."""

import threading
from queue import Queue, Empty
from typing import Callable, Any, Optional


class ThreadHelper:
    """Bridges worker threads to tkinter main thread using Queue + root.after()."""

    def __init__(self, root):
        self.root = root
        self._queue: Queue = Queue()
        self._poll()

    def run_in_thread(
        self,
        target: Callable,
        on_complete: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
        args: tuple = (),
        kwargs: dict = None,
    ) -> threading.Thread:
        """Run target function on a worker thread.

        Args:
            target: Function to run on worker thread.
            on_complete: Callback(result) on main thread when done.
            on_error: Callback(exception) on main thread on error.
            args: Positional args for target.
            kwargs: Keyword args for target.

        Returns:
            The started Thread object.
        """
        kwargs = kwargs or {}

        def wrapper():
            try:
                result = target(*args, **kwargs)
                self._queue.put(("complete", on_complete, result))
            except Exception as e:
                self._queue.put(("error", on_error, e))

        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()
        return thread

    def _poll(self):
        """Check queue every 50ms on main thread."""
        try:
            while True:
                msg_type, callback, data = self._queue.get_nowait()
                if callback is not None:
                    callback(data)
        except Empty:
            pass
        self.root.after(50, self._poll)

    def schedule_on_main(self, callback: Callable, *args):
        """Schedule a callback to run on the main thread."""
        self.root.after(0, lambda: callback(*args))
