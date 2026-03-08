"""Semantic output tokens for use-case results.

Tokens represent a single line of output with semantic information attached.
They are pure data — no formatting, no ANSI codes.  The delivery layer
(CLI, web, tests) renders tokens into a concrete format.

Design follows the hw-04 ``directory_tree`` pattern:

- **Producer** yields ``Token`` instances (pure data, no I/O).
- **Consumer** maps token kinds / span roles to colors and produces
  formatted output.
"""

from datetime import date
from typing import Literal, NamedTuple

TokenKind = Literal["success", "info", "data"]
"""Semantic category for an output line.

- ``success``: mutation confirmations ("Contact added.")
- ``info``: neutral / empty-state messages ("Address book is empty.")
- ``data``: structured data display (contact listings, phone numbers, dates)
"""

SpanRole = Literal["text", "name", "phone", "date"]
"""Semantic role of a text fragment within a token.

- ``text``:  plain / default text
- ``name``:  a contact name
- ``phone``: a phone number
- ``date``:  a date value
"""

SpanValue = str | date
"""Value carried by a span — either a string or a raw ``date``."""


class Span(NamedTuple):
    """A semantic fragment within a token line.

    ``value`` is the raw data (``str`` or ``date``).  The delivery layer
    decides how to render it (e.g. ``strftime`` for dates).
    """

    role: SpanRole
    value: SpanValue


class Token(NamedTuple):
    """A single line of semantic output from a use case.

    ``kind`` determines the overall category (success / info / data).
    ``spans`` holds one or more fragments that make up the line.
    """

    kind: TokenKind
    spans: tuple[Span, ...]


def plain_text(token: Token) -> str:
    """Concatenate all span values into a plain string."""
    return "".join(str(s.value) for s in token.spans)


# --- factory helpers --------------------------------------------------------


def success(*parts: str | Span) -> Token:
    """Create a success confirmation token.

    Bare strings become ``("text", ...)`` spans automatically.
    """
    return Token("success", _to_spans(parts))


def info(*parts: str | Span) -> Token:
    """Create an informational message token.

    Bare strings become ``("text", ...)`` spans automatically.
    """
    return Token("info", _to_spans(parts))


def data(*spans: Span) -> Token:
    """Create a structured data token from typed spans."""
    return Token("data", spans)


def _to_spans(parts: tuple[str | Span, ...]) -> tuple[Span, ...]:
    return tuple(Span("text", p) if isinstance(p, str) else p for p in parts)
