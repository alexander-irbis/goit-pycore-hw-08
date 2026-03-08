"""Application services (use cases).

Pure functions that orchestrate domain operations.  No I/O, no formatting.
Raise ``BotUsageError`` for argument validation failures and
``BotExecutionError`` when a command cannot be completed.

Each use case yields a stream of :class:`Token` objects — semantic output
lines that the delivery layer renders into a concrete format (ANSI, HTML,
plain text).
"""

from collections.abc import Iterator

from ..domain.address_book import AddressBook
from .errors import BotExecutionError
from .tokens import Span, Token, data, info, success


def add_contact(book: AddressBook, name: str, phone: str) -> Iterator[Token]:
    """Add a contact or add a phone to an existing contact."""
    record = book.find(name)
    if record is None:
        from ..domain.record import Record

        record = Record(name)
        record.add_phone(phone)
        book.add_record(record)
        yield success("Contact added.")
        return

    record.add_phone(phone)
    yield success("Phone added to ", Span("name", record.name.value), ".")


def change_phone(
    book: AddressBook, name: str, old_phone: str, new_phone: str
) -> Iterator[Token]:
    """Replace a phone number on an existing contact."""
    record = book.find(name)
    if record is None:
        raise BotExecutionError(f"Contact {name!r} not found.")

    record.edit_phone(old_phone, new_phone)
    yield success("Phone changed for ", Span("name", record.name.value), ".")


def get_phones(book: AddressBook, name: str) -> Iterator[Token]:
    """Yield phone numbers for a contact as a single data token."""
    record = book.find(name)
    if record is None:
        raise BotExecutionError(f"Contact {name!r} not found.")

    phones = sorted(p.value for p in record.phones)
    spans: list[Span] = []
    for i, p in enumerate(phones):
        if i > 0:
            spans.append(Span("text", "; "))
        spans.append(Span("phone", p))
    yield data(*spans)


def get_all_contacts(book: AddressBook) -> Iterator[Token]:
    """Yield all contacts as data tokens, sorted by name."""
    records = sorted(book, key=lambda r: r.name.normalized)
    if not records:
        yield info("Address book is empty.")
        return

    for record in records:
        phones = sorted(p.value for p in record.phones)
        if phones:
            spans: list[Span] = [Span("name", record.name.value), Span("text", ": ")]
            for i, p in enumerate(phones):
                if i > 0:
                    spans.append(Span("text", "; "))
                spans.append(Span("phone", p))
            yield data(*spans)
        else:
            yield data(Span("name", record.name.value))


def set_birthday(book: AddressBook, name: str, birthday: str) -> Iterator[Token]:
    """Set the birthday for an existing contact."""
    record = book.find(name)
    if record is None:
        raise BotExecutionError(f"Contact {name!r} not found.")

    record.add_birthday(birthday)
    yield success("Birthday set for ", Span("name", record.name.value), ".")


def show_birthday(book: AddressBook, name: str) -> Iterator[Token]:
    """Yield the birthday for a contact."""
    record = book.find(name)
    if record is None:
        raise BotExecutionError(f"Contact {name!r} not found.")

    if record.birthday is None:
        yield info("No birthday set for ", Span("name", record.name.value), ".")
        return

    yield data(Span("date", record.birthday.value))


def get_birthdays(book: AddressBook) -> Iterator[Token]:
    """Yield upcoming birthdays as data tokens."""
    upcoming = sorted(
        book.get_upcoming_birthdays(),
        key=lambda u: u.congratulation_date,
    )
    if not upcoming:
        yield info("No upcoming birthdays.")
        return

    for ub in upcoming:
        yield data(
            Span("name", ub.record.name.value),
            Span("text", ": "),
            Span("date", ub.congratulation_date),
        )
