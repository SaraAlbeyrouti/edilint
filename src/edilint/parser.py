"""Turn raw EDIFACT text into a simple list of segments.

pydifact does the tokenizing (UNA, separators, release character).
We normalise its output so every element is a list of components,
which makes the rest of the code simpler.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

from pydifact.exceptions import EDISyntaxError
from pydifact.parser import Parser


class EdilintError(Exception):
    """Base error for edilint."""


class ParseError(EdilintError):
    """The input could not be read as EDIFACT."""


@dataclass(frozen=True)
class Segment:
    tag: str
    elements: list[list[str]]

    def get(self, element: int, component: int = 0) -> str:
        """Return a value by position (0-based), or "" if it isn't there."""
        if element >= len(self.elements):
            return ""
        comps = self.elements[element]
        if component >= len(comps):
            return ""
        return comps[component]


def parse_segments(text: str) -> list[Segment]:
    """Parse EDIFACT text into segments. Raises ParseError on bad input."""
    if not text.strip():
        raise ParseError("The file is empty.")
    try:
        with warnings.catch_warnings():
            # pydifact warns about missing directory XML files; we don't use them.
            warnings.simplefilter("ignore")
            raw = list(Parser().parse(text.strip()))
    except EDISyntaxError as exc:
        raise ParseError(f"Not valid EDIFACT syntax: {exc}") from exc

    segments: list[Segment] = []
    for seg in raw:
        if seg.tag == "UNA":
            continue
        elements = [el if isinstance(el, list) else [el] for el in seg.elements]
        segments.append(Segment(tag=seg.tag.strip(), elements=elements))

    if not segments:
        raise ParseError("No EDIFACT segments found.")
    return segments
