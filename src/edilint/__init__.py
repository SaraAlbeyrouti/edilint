"""edilint: plain-English summaries and checks for EDIFACT/EANCOM files."""

from __future__ import annotations

from pathlib import Path

from edilint.desadv import DesadvSummary, UnsupportedMessageError, summarize
from edilint.parser import EdilintError, ParseError, parse_segments

__all__ = [
    "DesadvSummary",
    "EdilintError",
    "ParseError",
    "UnsupportedMessageError",
    "parse",
    "read_text",
]
__version__ = "0.1.0"


def read_text(path: str | Path) -> str:
    """Read a file as UTF-8, falling back to Latin-1 (common for UNOC files)."""
    data = Path(path).read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def _is_file(value: str) -> bool:
    try:
        return Path(value).is_file()
    except OSError:  # e.g. a long string that can't be a file name
        return False


def parse(path_or_text: str | Path) -> DesadvSummary:
    """Parse a DESADV from a file path or raw EDIFACT text."""
    if isinstance(path_or_text, Path):
        text = read_text(path_or_text)
    elif "'" not in path_or_text and _is_file(path_or_text):
        # EDIFACT text always contains the segment terminator, file paths don't.
        text = read_text(path_or_text)
    else:
        text = path_or_text
    return summarize(parse_segments(text))
