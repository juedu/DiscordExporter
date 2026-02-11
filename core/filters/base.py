"""Base filter class for the filter pipeline."""

from abc import ABC, abstractmethod

from state.models import DiscordMessage


class FilterBase(ABC):
    """Abstract base class for all message filters.

    Each filter implements a specific filtering strategy and can be
    composed into a pipeline via FilterPipeline.
    """

    @abstractmethod
    def apply(self, messages: list[DiscordMessage]) -> list[DiscordMessage]:
        """Apply this filter to a list of messages.

        Args:
            messages: Input messages to filter.

        Returns:
            Filtered list of messages.
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name for this filter."""
        pass

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r}>"
