# goit-pycore-hw-08

## Requirements

- Python 3.14+
- uv

## Quick start

```bash
uv sync
uv run python -m goit_pycore_hw_08.delivery.cli
```

Use `--no-color` to disable ANSI colors.

## Tests

```bash
uv run pytest
```

## Git hooks (optional, check-only)

This repository ships a **check-only** hooks set under `.githooks/`:

- `pre-commit`: `ruff format --check` + `ruff check`
- `pre-push`: `pytest`

To activate:

```bash
git config --local core.hooksPath .githooks
```

## Project layout

```
src/goit_pycore_hw_08/
    domain/                  # pure business logic, zero external dependencies
        fields/              # value objects (leaf nodes)
            name.py          # Name — original + normalized form, casefold
            phone.py         # Phone — validates exactly 10 digits
            birthday.py      # Birthday — validates DD.MM.YYYY, stores date
        record.py            # Record — entity, Name + set of Phones + Birthday
        address_book.py      # AddressBook — aggregate, dict keyed by normalized name

    app/                     # use cases / application services
        tokens.py            # Token, Span — semantic output contract
        services.py          # use cases yield Iterator[Token]
        errors.py            # BotUsageError, BotExecutionError

    delivery/                # external interface adapters
        cli/                 # terminal REPL — input parsing, themed output

tests/
```

## Architecture

### Layered architecture

The project follows a layered architecture with strict dependency direction:

```
delivery/ ──→ app/ ──→ domain/
```

Dependencies flow inward: outer layers depend on inner layers, never the
reverse.  The domain layer has zero imports from any other layer.

**domain/** — pure business logic.  Value objects (`Name`, `Phone`), entities
(`Record`), and aggregates (`AddressBook`).  No I/O, no framework dependencies,
fully testable in isolation.

**app/** — application services (use cases).  Each use case orchestrates domain
objects and yields a stream of `Token` objects — semantic output that the
delivery layer renders into a concrete format (ANSI colors, plain text, HTML).
Use cases: `add_contact`, `change_phone`, `get_phones`, `get_all_contacts`,
`set_birthday`, `show_birthday`, `get_birthdays`.

**delivery/** — interface adapters.  The CLI REPL lives here: it parses user
input, calls use cases from `app/`, and renders tokens into themed console
output.  Delivery never touches domain internals directly — it goes through
`app/`.

### Why separate delivery from app?

The `app/` layer is interface-agnostic.  The same use cases can be called from
a CLI, an HTTP API, a web frontend, or a test harness.  When the project
evolves to a client-server model:

- `delivery/api/` — HTTP/gRPC server, calls `app/` use cases
- `delivery/web/` — web frontend
- `delivery/cli/` — terminal client, talks to API instead of `app/` directly

The CLI moves from a direct orchestrator to a remote client — the rest of the
architecture stays intact.

### Token-stream output

Use cases don't return strings — they yield `Token` objects with semantic
`Span`s.  Each span carries a role (`text`, `name`, `phone`, `date`) and a
raw value (string or `datetime.date`).  The delivery layer maps roles to
presentation: ANSI colors in the CLI, HTML tags in a web UI, plain text in
tests.

This is the same producer/consumer pattern used in hw-04's directory tree:
the producer yields structured data, the consumer decides how to render it.

```
┌─────────────────────────────┐                         ┌──────────────────┐
│  app/services.py            │   Token(kind, spans)    │  cli/bot.py      │
│  yield data(                │  ─────────────────────→ │  render_token()  │
│    Span("name", "Alice"),   │                         │  _format_value() │
│    Span("text", ": "),      │                         └──────────────────┘
│    Span("phone", "050…")    │
│  )                          │
└─────────────────────────────┘
```

Formatting decisions (date strftime, phone digit grouping) live in the
delivery layer, not in the app layer — the app only carries raw values.

### Why AddressBook uses composition, not `UserDict`

`AddressBook` wraps a private `dict` instead of inheriting from `UserDict`.
Inheriting from `UserDict` would expose the full dict API (`__setitem__`,
`pop`, `update`, `clear`, etc.), allowing callers to bypass the aggregate's
validation — duplicate checks and name normalization.

With composition, `AddressBook` exposes only the operations that make domain
sense (`add_record`, `find`, `delete`, iteration) and the internal `dict`
remains inaccessible.  The aggregate controls its boundary.
