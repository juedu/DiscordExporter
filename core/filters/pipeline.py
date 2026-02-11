"""Filter pipeline for chaining multiple filters."""

from typing import Callable, Optional

from state.models import DiscordMessage
from core.filters.base import FilterBase

# Type alias for the progress callback.
# Signature: (filter_index, total_filters, remaining_count)
ProgressCallback = Callable[[int, int, int], None]


class FilterPipeline:
    """Chains multiple filters and applies them in order.

    Filters are executed sequentially. Each filter receives the output
    of the previous filter, producing a progressively refined message list.
    """

    def __init__(self) -> None:
        self._filters: list[FilterBase] = []

    def add(self, filter_instance: FilterBase) -> "FilterPipeline":
        """Add a filter to the end of the pipeline.

        Args:
            filter_instance: A concrete FilterBase implementation.

        Returns:
            Self for method chaining.
        """
        self._filters.append(filter_instance)
        return self

    def execute(
        self,
        messages: list[DiscordMessage],
        progress_callback: Optional[ProgressCallback] = None,
    ) -> list[DiscordMessage]:
        """Run all filters in order against the message list.

        Args:
            messages: The input messages to filter.
            progress_callback: Optional callable invoked after each filter
                with (filter_index, total_filters, remaining_count).

        Returns:
            The filtered list of messages.
        """
        total = len(self._filters)
        result = list(messages)

        for index, active_filter in enumerate(self._filters):
            result = active_filter.apply(result)

            if progress_callback is not None:
                progress_callback(index, total, len(result))

        return result

    @property
    def filters(self) -> list[FilterBase]:
        """Return a shallow copy of the current filter list."""
        return list(self._filters)

    def clear(self) -> None:
        """Remove all filters from the pipeline."""
        self._filters.clear()

    def __len__(self) -> int:
        return len(self._filters)

    def __repr__(self) -> str:
        names = [f.name for f in self._filters]
        return f"<FilterPipeline filters={names}>"
