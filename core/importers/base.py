"""Base importer interface."""

from abc import ABC, abstractmethod
from state.models import DiscordMessage


class ImporterBase(ABC):
    """Abstract base class for file importers."""

    @abstractmethod
    def can_import(self, file_path: str) -> bool:
        """Check if this importer can handle the given file."""
        pass

    @abstractmethod
    def import_file(self, file_path: str) -> list[DiscordMessage]:
        """Import messages from a file.

        Args:
            file_path: Path to the file to import.

        Returns:
            List of parsed DiscordMessage objects.
        """
        pass

    @abstractmethod
    def get_channel_info(self, file_path: str) -> dict:
        """Get channel metadata from file without full parsing.

        Returns:
            Dict with keys: channel_name, guild_name, message_count
        """
        pass

    @property
    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """List of supported file extensions."""
        pass
