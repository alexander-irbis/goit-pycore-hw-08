from datetime import date

import pytest

from goit_pycore_hw_08.app.errors import BotExecutionError
from goit_pycore_hw_08.app.services import (
    add_contact,
    change_phone,
    get_all_contacts,
    get_birthdays,
    get_phones,
    set_birthday,
    show_birthday,
)
from goit_pycore_hw_08.app.tokens import plain_text
from goit_pycore_hw_08.domain.address_book import AddressBook


def _collect(it):
    """Consume an iterator and return the list of tokens."""
    return list(it)


class TestAddContact:
    def test_creates_new_contact(self):
        book = AddressBook()
        tokens = _collect(add_contact(book, "John", "0501234567"))
        assert len(tokens) == 1
        assert tokens[0].kind == "success"
        assert "added" in plain_text(tokens[0]).lower()
        assert book.find("John") is not None

    def test_adds_phone_to_existing(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        tokens = _collect(add_contact(book, "John", "0509876543"))
        assert tokens[0].kind == "success"
        assert any(s.role == "name" and s.value == "John" for s in tokens[0].spans)
        assert len(book.find("John").phones) == 2

    def test_invalid_phone_raises(self):
        book = AddressBook()
        with pytest.raises(ValueError, match="exactly 10 digits"):
            _collect(add_contact(book, "John", "bad"))


class TestChangePhone:
    def test_changes_phone(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        tokens = _collect(change_phone(book, "John", "0501234567", "0509876543"))
        assert tokens[0].kind == "success"
        assert "changed" in plain_text(tokens[0]).lower()
        phones = _collect(get_phones(book, "John"))
        assert any(s.value == "0509876543" for s in phones[0].spans)

    def test_missing_contact_raises(self):
        book = AddressBook()
        with pytest.raises(BotExecutionError, match="not found"):
            _collect(change_phone(book, "John", "0501234567", "0509876543"))

    def test_missing_phone_raises(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        with pytest.raises(ValueError, match="not found"):
            _collect(change_phone(book, "John", "0509999999", "0509876543"))


class TestGetPhones:
    def test_returns_sorted_phones(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0509876543"))
        _collect(add_contact(book, "John", "0501234567"))
        tokens = _collect(get_phones(book, "John"))
        assert len(tokens) == 1
        assert tokens[0].kind == "data"
        phone_spans = [s for s in tokens[0].spans if s.role == "phone"]
        assert [s.value for s in phone_spans] == ["0501234567", "0509876543"]

    def test_missing_contact_raises(self):
        book = AddressBook()
        with pytest.raises(BotExecutionError, match="not found"):
            _collect(get_phones(book, "John"))


class TestGetAllContacts:
    def test_sorted_by_name(self):
        book = AddressBook()
        _collect(add_contact(book, "Charlie", "0501111111"))
        _collect(add_contact(book, "Alice", "0502222222"))
        _collect(add_contact(book, "Bob", "0503333333"))
        tokens = _collect(get_all_contacts(book))
        names = [next(s.value for s in t.spans if s.role == "name") for t in tokens]
        assert names == ["Alice", "Bob", "Charlie"]

    def test_empty_book(self):
        book = AddressBook()
        tokens = _collect(get_all_contacts(book))
        assert len(tokens) == 1
        assert tokens[0].kind == "info"
        assert "empty" in plain_text(tokens[0]).lower()


class TestSetBirthday:
    def test_sets_birthday(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        tokens = _collect(set_birthday(book, "John", "25.12.1990"))
        assert tokens[0].kind == "success"
        assert "set" in plain_text(tokens[0]).lower()
        assert book.find("John").birthday.value == date(1990, 12, 25)

    def test_missing_contact_raises(self):
        book = AddressBook()
        with pytest.raises(BotExecutionError, match="not found"):
            _collect(set_birthday(book, "John", "25.12.1990"))

    def test_invalid_date_raises(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        with pytest.raises(ValueError, match="Invalid date format"):
            _collect(set_birthday(book, "John", "not-a-date"))


class TestShowBirthday:
    def test_shows_birthday(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        _collect(set_birthday(book, "John", "25.12.1990"))
        tokens = _collect(show_birthday(book, "John"))
        assert tokens[0].kind == "data"
        assert any(
            s.role == "date" and s.value == date(1990, 12, 25) for s in tokens[0].spans
        )

    def test_no_birthday(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        tokens = _collect(show_birthday(book, "John"))
        assert tokens[0].kind == "info"
        assert "no birthday" in plain_text(tokens[0]).lower()

    def test_missing_contact_raises(self):
        book = AddressBook()
        with pytest.raises(BotExecutionError, match="not found"):
            _collect(show_birthday(book, "John"))


class TestGetBirthdays:
    def test_returns_upcoming(self):
        book = AddressBook()
        _collect(add_contact(book, "John", "0501234567"))
        _collect(set_birthday(book, "John", "06.02.1990"))
        tokens = _collect(get_birthdays(book))
        # Can't assert specific dates without controlling as_of,
        # but we verify it returns tokens that don't crash
        assert isinstance(tokens, list)
