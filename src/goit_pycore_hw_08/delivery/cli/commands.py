"""CLI command handlers.

Thin wrappers: unpack args, call a use case from ``app.services``,
yield the resulting token stream.  All handlers share the signature::

    handler(*args: str, book: AddressBook) -> Iterator[Token]
"""

from collections.abc import Iterator

from ...app.errors import BotUsageError
from ...app.services import (
    add_contact,
    change_phone,
    get_all_contacts,
    get_birthdays,
    get_phones,
    set_birthday,
    show_birthday,
)
from ...app.tokens import Token, info
from ...domain.address_book import AddressBook
from .bot import CommandHandler


def handle_hello(*args: str, book: AddressBook) -> Iterator[Token]:
    """Say hello and ask how to help.

    USAGE: hello
    """
    try:
        () = args
    except ValueError as e:
        raise BotUsageError("hello expects no arguments") from e

    yield info("Hello! How can I help you?")


def handle_add(*args: str, book: AddressBook) -> Iterator[Token]:
    """Add a contact or add a phone to an existing contact.

    USAGE: add <name> <phone>

    Command parameters:
        name:  Contact name.
        phone: Phone number (exactly 10 digits).
    """
    try:
        (name, phone) = args
    except ValueError as e:
        raise BotUsageError("add expects exactly 2 arguments: <name> <phone>") from e

    yield from add_contact(book, name, phone)


def handle_change(*args: str, book: AddressBook) -> Iterator[Token]:
    """Change an existing contact's phone number.

    USAGE: change <name> <old_phone> <new_phone>

    Command parameters:
        name:      Contact name (must already exist).
        old_phone: Current phone number to replace.
        new_phone: New phone number.
    """
    try:
        (name, old_phone, new_phone) = args
    except ValueError as e:
        raise BotUsageError(
            "change expects exactly 3 arguments: <name> <old_phone> <new_phone>"
        ) from e

    yield from change_phone(book, name, old_phone, new_phone)


def handle_phone(*args: str, book: AddressBook) -> Iterator[Token]:
    """Show all phone numbers for a contact.

    USAGE: phone <name>

    Command parameters:
        name: Contact name (must already exist).
    """
    try:
        (name,) = args
    except ValueError as e:
        raise BotUsageError("phone expects exactly 1 argument: <name>") from e

    yield from get_phones(book, name)


def handle_all(*args: str, book: AddressBook) -> Iterator[Token]:
    """List all contacts with their phone numbers.

    USAGE: all
    """
    try:
        () = args
    except ValueError as e:
        raise BotUsageError("all expects no arguments") from e

    yield from get_all_contacts(book)


def handle_add_birthday(*args: str, book: AddressBook) -> Iterator[Token]:
    """Set the birthday for a contact.

    USAGE: add-birthday <name> <DD.MM.YYYY>

    Command parameters:
        name:     Contact name (must already exist).
        birthday: Date in DD.MM.YYYY format.
    """
    try:
        (name, birthday) = args
    except ValueError as e:
        raise BotUsageError(
            "add-birthday expects exactly 2 arguments: <name> <DD.MM.YYYY>"
        ) from e

    yield from set_birthday(book, name, birthday)


def handle_show_birthday(*args: str, book: AddressBook) -> Iterator[Token]:
    """Show the birthday of a contact.

    USAGE: show-birthday <name>

    Command parameters:
        name: Contact name (must already exist).
    """
    try:
        (name,) = args
    except ValueError as e:
        raise BotUsageError("show-birthday expects exactly 1 argument: <name>") from e

    yield from show_birthday(book, name)


def handle_birthdays(*args: str, book: AddressBook) -> Iterator[Token]:
    """Show upcoming birthdays (next 7 days).

    USAGE: birthdays
    """
    try:
        () = args
    except ValueError as e:
        raise BotUsageError("birthdays expects no arguments") from e

    yield from get_birthdays(book)


def default_commands() -> dict[str, CommandHandler]:
    """Default command registry."""
    return {
        "hello": handle_hello,
        "add": handle_add,
        "change": handle_change,
        "phone": handle_phone,
        "all": handle_all,
        "add-birthday": handle_add_birthday,
        "show-birthday": handle_show_birthday,
        "birthdays": handle_birthdays,
    }
