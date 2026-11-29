"""
Todoosy - Markdown-based todo system
"""

from importlib.metadata import PackageNotFoundError, version as _pkg_version

from .parser import parse, parse_iso_datetime, ParseResult
from .formatter import format
from .linter import lint, LintResult
from .query import (
    query_upcoming,
    query_misc,
    query_by_hashtag,
    list_hashtags,
    UpcomingResult,
    MiscResult,
    HashtagItem,
    HashtagResult,
    HashtagListResult,
)
from .settings import parse_scheme, parse_settings
from .sequence import (
    analyze_sequence,
    renumber_children,
    insert_sequenced_item,
    remove_sequenced_item,
    convert_to_sequence,
    convert_to_bullets,
    SequenceInfo,
    SequenceGap,
    SequenceDuplicate,
)
from .types import (
    AST,
    ItemNode,
    ItemMetadata,
    Warning,
    UpcomingItem,
    MiscItem,
    Scheme,
    Settings,
    SettingValue,
)

__all__ = [
    'parse_iso_datetime',
    'parse',
    'ParseResult',
    'format',
    'lint',
    'LintResult',
    'query_upcoming',
    'query_misc',
    'query_by_hashtag',
    'list_hashtags',
    'UpcomingResult',
    'MiscResult',
    'HashtagItem',
    'HashtagResult',
    'HashtagListResult',
    'parse_scheme',
    'parse_settings',
    'analyze_sequence',
    'renumber_children',
    'insert_sequenced_item',
    'remove_sequenced_item',
    'convert_to_sequence',
    'convert_to_bullets',
    'SequenceInfo',
    'SequenceGap',
    'SequenceDuplicate',
    'AST',
    'ItemNode',
    'ItemMetadata',
    'Warning',
    'UpcomingItem',
    'MiscItem',
    'Scheme',
    'Settings',
    'SettingValue',
]

try:
    __version__ = _pkg_version('todoosy')
except PackageNotFoundError:  # running from a source tree that is not installed
    __version__ = '0.0.0'
