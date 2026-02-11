"""Filter system for Discord message processing."""

from core.filters.base import FilterBase
from core.filters.pipeline import FilterPipeline
from core.filters.bot_filter import BotFilter
from core.filters.ooc_filter import OOCFilter
from core.filters.date_filter import DateFilter
from core.filters.user_filter import UserFilter
from core.filters.content_filter import ContentFilter
from core.filters.trpg_system_filter import TRPGSystemFilter

__all__ = [
    "FilterBase",
    "FilterPipeline",
    "BotFilter",
    "OOCFilter",
    "DateFilter",
    "UserFilter",
    "ContentFilter",
    "TRPGSystemFilter",
]
