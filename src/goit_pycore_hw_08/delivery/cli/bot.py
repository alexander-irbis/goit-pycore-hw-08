"""REPL infrastructure: I/O, parsing, error boundary, and the main loop."""

from __future__ import annotations

import inspect
import shlex
import sys
from collections.abc import Callable, Iterator
from typing import NamedTuple

from ...app.errors import BotError, BotExecutionError, BotUsageError
from ...app.tokens import Span, Token
from ...domain.address_book import AddressBook

CommandHandler = Callable[..., Iterator[Token]]


class Theme(NamedTuple):
    """Semantic color theme for console output."""

    header: str
    command: str
    error: str
    success: str
    name: str
    phone: str
    date: str
    prompt_identity: str
    prompt_symbol: str
    reset: str


NO_COLOR = Theme("", "", "", "", "", "", "", "", "", "")


def make_theme(colorize: bool) -> Theme:
    if not colorize:
        return NO_COLOR
    try:
        from colorama import Fore, Style, just_fix_windows_console
    except ImportError:
        return NO_COLOR

    just_fix_windows_console()
    return Theme(
        header=Fore.YELLOW,
        command=Fore.CYAN,
        error=Fore.RED,
        success=Fore.GREEN,
        name=Fore.MAGENTA,
        phone=Fore.WHITE,
        date=Fore.YELLOW,
        prompt_identity=Fore.CYAN,
        prompt_symbol=Fore.YELLOW,
        reset=Style.RESET_ALL,
    )


class IO(NamedTuple):
    """I/O dependencies for the REPL (injectable for tests)."""

    input_fn: Callable[[str], str]
    output_fn: Callable[[str], None]
    theme: Theme = NO_COLOR


def parse_command(line: str) -> list[str]:
    """Parse a raw command line into argv-like tokens.

    Uses shell-style splitting (supports quotes).  The command name
    (first token) is normalized to lower-case.
    """
    try:
        parts = shlex.split(line)
    except ValueError as e:
        raise BotUsageError("invalid command line (check quotes)") from e

    if parts:
        parts[0] = parts[0].casefold()
    return parts


def format_prompt(identity: str, theme: Theme) -> str:
    return (
        f"{theme.prompt_identity}{identity}{theme.reset} "
        f"{theme.prompt_symbol}>{theme.reset} "
    )


# -- Token rendering ---------------------------------------------------------

_DATE_FORMAT = "%d.%m.%Y"

_SPAN_ROLE_THEME_ATTR = {"name": "name", "phone": "phone", "date": "date"}


def _format_value(span: Span) -> str:
    """Convert a span's raw value to a display string.

    Formatting depends on the span role:

    - ``date``:  ``datetime.date`` → DD.MM.YYYY
    - ``phone``: 10-digit string   → ``XXX XXX XX XX``
    - everything else: passed through via ``str()``.
    """
    v = span.value
    match span.role:
        case "date":
            return v.strftime(_DATE_FORMAT)
        case "phone":
            return f"{v[:3]} {v[3:6]} {v[6:8]} {v[8:]}"
        case _:
            return str(v)


def render_token(token: Token, theme: Theme) -> str:
    """Render a semantic token into a themed string.

    - **success**: ``text`` spans get ``theme.success``; typed spans (name,
      phone, date) get their own color.
    - **data**: each span colored by its role; ``text`` spans are uncolored.
    - **info**: no coloring (plain text).
    """
    colorize = theme != NO_COLOR
    if not colorize:
        return "".join(_format_value(s) for s in token.spans)

    kind = token.kind
    parts: list[str] = []

    if kind == "success":
        for span in token.spans:
            text = _format_value(span)
            attr = _SPAN_ROLE_THEME_ATTR.get(span.role)
            if attr is not None:
                color = getattr(theme, attr)
                parts.append(f"{color}{text}{theme.reset}")
            else:
                parts.append(f"{theme.success}{text}{theme.reset}")
        return "".join(parts)

    if kind == "data":
        for span in token.spans:
            text = _format_value(span)
            attr = _SPAN_ROLE_THEME_ATTR.get(span.role)
            if attr is not None:
                color = getattr(theme, attr)
                parts.append(f"{color}{text}{theme.reset}")
            else:
                parts.append(text)
        return "".join(parts)

    # info — no coloring
    return "".join(_format_value(s) for s in token.spans)


# -- Help --------------------------------------------------------------------


def _help_placeholder(*args: str, book: AddressBook) -> Iterator[Token]:
    """Show help for commands.

    USAGE: help [command]

    Command parameters:
        command: Optional command name. If provided, prints
            detailed help for that command.
    """
    return iter(())  # pragma: no cover


def _exit_placeholder(*args: str, book: AddressBook) -> Iterator[Token]:
    """Exit the program.

    USAGE: exit
    """
    return iter(())  # pragma: no cover


def _all_commands(commands: dict[str, CommandHandler]) -> dict[str, CommandHandler]:
    all_cmds: dict[str, CommandHandler] = dict(commands)
    all_cmds.setdefault("help", _help_placeholder)
    all_cmds.setdefault("exit", _exit_placeholder)
    all_cmds.setdefault("quit", _exit_placeholder)
    return all_cmds


def iter_help_lines(
    commands: dict[str, CommandHandler],
    *,
    io: IO = IO(lambda _: "", lambda _: None),
) -> list[str]:
    """Build formatted help lines for all commands."""
    theme = io.theme
    colorize = theme != NO_COLOR

    all_cmds = _all_commands(commands)
    width = max((len(name) for name in all_cmds), default=0)

    header = f"{theme.header}Commands:{theme.reset}" if colorize else "Commands:"
    lines: list[str] = [header]
    for name in sorted(all_cmds):
        handler = all_cmds[name]
        doc = inspect.getdoc(handler) or ""
        title = doc.splitlines()[0] if doc else ""
        padded = f"{name:<{width}}"
        if colorize:
            padded = f"{theme.command}{padded}{theme.reset}"
        lines.append(f"  {padded}  {title}")
    return lines


def handle_help(
    *args: str,
    io: IO,
    commands: dict[str, CommandHandler],
) -> None:
    """Show help listing or detailed help for a single command."""
    theme = io.theme
    colorize = theme != NO_COLOR

    if not args:
        for line in iter_help_lines(commands, io=io):
            io.output_fn(line)
        return

    try:
        (topic,) = args
    except ValueError as e:
        raise BotUsageError("help expects 0 or 1 arguments: [command]") from e

    topic = topic.casefold()
    handler = _all_commands(commands).get(topic)
    if handler is None:
        io.output_fn(f"{theme.error}Unknown command:{theme.reset} {topic}")
        return

    header = f"Help for {topic}:"
    if colorize:
        io.output_fn(f"{theme.header}{header}{theme.reset}")
    else:
        io.output_fn(header)

    doc = inspect.getdoc(handler) or ""
    if not doc:
        io.output_fn("(no documentation)")
        return
    for line in doc.splitlines():
        io.output_fn(line)


# -- REPL --------------------------------------------------------------------


def run(
    *,
    identity: str,
    book: AddressBook,
    io: IO,
    commands: dict[str, CommandHandler],
    on_change: Callable[[], None] | None = None,
) -> None:
    """Run the assistant bot REPL."""
    theme = io.theme
    colorize = theme != NO_COLOR

    prompt = format_prompt(identity, theme)

    welcome = "Welcome to the assistant bot!"
    if colorize:
        io.output_fn(f"{theme.success}{welcome}{theme.reset}")
    else:
        io.output_fn(welcome)

    goodbye = "Good bye!"

    def _print_goodbye() -> None:
        if colorize:
            io.output_fn(f"{theme.success}{goodbye}{theme.reset}")
        else:
            io.output_fn(goodbye)

    while True:
        try:
            if colorize:
                # Print colored prompt separately so that ANSI escapes
                # don't confuse readline's character-width accounting.
                sys.stdout.write(prompt)
                sys.stdout.flush()
                raw = io.input_fn("")
            else:
                raw = io.input_fn(prompt)
        except EOFError, KeyboardInterrupt:
            io.output_fn("")
            _print_goodbye()
            return
        except UnicodeDecodeError:
            io.output_fn(
                f"{theme.error}Input error:{theme.reset} "
                "could not decode input. Backspace may not correctly "
                "erase non-ASCII (e.g. Cyrillic) characters in some "
                "terminals. Please clear the line and try again."
            )
            continue

        try:
            argv = parse_command(raw.strip())
        except BotUsageError as e:
            io.output_fn(f"{theme.error}Invalid usage:{theme.reset} {e}")
            continue
        if not argv:
            continue

        cmd = argv[0]
        if cmd in {"exit", "quit"}:
            _print_goodbye()
            return

        if cmd == "help":
            try:
                handle_help(*argv[1:], io=io, commands=commands)
            except BotUsageError as e:
                io.output_fn(f"{theme.error}Invalid usage:{theme.reset} {e}")
            continue

        handler = commands.get(cmd)
        if handler is None:
            io.output_fn(f"{theme.error}Unknown command:{theme.reset} {' '.join(argv)}")
            continue

        try:
            for token in handler(*argv[1:], book=book):
                io.output_fn(render_token(token, theme))
        except BotUsageError as e:
            io.output_fn(f"{theme.error}Invalid usage:{theme.reset} {e}")
            continue
        except BotExecutionError as e:
            io.output_fn(f"{theme.error}Error:{theme.reset} {e}")
            continue
        except BotError as e:
            io.output_fn(f"{theme.error}Error:{theme.reset} {e}")
            continue
        except Exception as e:
            io.output_fn(
                f"{theme.error}Internal error:{theme.reset} {e}. "
                "Please contact the developer."
            )
            continue

        if on_change is not None:
            on_change()
