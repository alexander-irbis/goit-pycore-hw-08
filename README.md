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
        ports.py             # AddressBookRepository — abstract persistence port
        tokens.py            # Token, Span — semantic output contract
        services.py          # use cases yield Iterator[Token]
        errors.py            # BotUsageError, BotExecutionError

    infrastructure/          # concrete adapters for external systems
        file_repository.py   # FileAddressBookRepository — crash-safe gzip+JSON (default)
        naive_repository.py  # NaiveAddressBookRepository — pickle-based (see below)

    delivery/                # external interface adapters
        cli/                 # terminal REPL — input parsing, themed output

tests/
```

## Architecture

### Layered architecture

The project follows a layered architecture with strict dependency direction:

```
delivery/ ──→ app/ ──→ domain/
                ↑
infrastructure/ ┘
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

### Persistence

Persistence is decoupled from the domain via the **repository port** pattern.
The abstract interface `AddressBookRepository` (`app/ports.py`) declares two
operations: `load() → AddressBook` and `save(book)`.  Concrete adapters live
in `infrastructure/` and implement this interface.

Data is stored in the `env/` directory under the current working directory.
In a production application this would typically be something like
`~/.assistant_bot/`, but since this is an educational project it is better
to keep data local to avoid conflicts with other homework submissions.
The directory can be overridden with `--data-dir`.

The address book is saved after every successful command, not on exit.
If the process crashes, is killed by the OS, or the user closes the terminal,
a save-on-exit strategy would lose all changes made during the session.
Save-on-change narrows the data loss window to at most the current
operation.  For an address book the overhead is negligible — the data is
small and gzip compression is fast.

The default adapter — `FileAddressBookRepository` — serializes the address
book to a gzip-compressed versioned JSON file (`address_book.json.gz`).  It
addresses all four problems listed below by using an explicit DTO-based
format, gzip compression (`gzip` from the standard library — fast and
lightweight), a crash-safe write protocol (write-new → delete-old → rename),
and an advisory file lock against concurrent instances.

The project also ships `NaiveAddressBookRepository` — a minimal pickle-based
adapter retained as a pedagogical counterexample.  It serializes the entire
`AddressBook` object graph directly, and is deliberately called "naive"
because of the following trade-offs:

1. **No migration path.**  Any change to the domain model's class layout
   (renamed attribute, added field, moved module) breaks deserialization of
   existing data files.  There is no schema versioning or migration mechanism.

2. **No partial-write protection.**  If the process crashes mid-save, the
   data file may be left truncated or corrupt — data loss with no recovery.

3. **Domain leaks into infrastructure.**  The on-disk format is a byte-level
   mirror of in-memory Python objects.  Internal implementation details of
   the domain model (private attributes, class hierarchy) become part of the
   storage contract.  A change in one forces a change in the other — tight
   coupling that the layered architecture is designed to avoid.

4. **No independent optimization of storage vs. memory.**  In-memory
   structures benefit from denormalization, indexes, and fast-lookup maps.
   On-disk format should optimize for size and stability.  When `pickle`
   serializes the object graph as-is, both concerns are fused and neither
   can be optimized independently.
