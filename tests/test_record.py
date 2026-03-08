from datetime import date

import pytest

from goit_pycore_hw_08.domain.fields import Phone
from goit_pycore_hw_08.domain.record import Record


class TestRecord:
    def test_create_with_name(self):
        r = Record("John")
        assert r.name.value == "John"
        assert r.phones == frozenset()

    def test_add_phone(self):
        r = Record("John")
        r.add_phone("0501234567")
        assert Phone("0501234567") in r.phones

    def test_add_duplicate_phone_is_idempotent(self):
        r = Record("John")
        r.add_phone("0501234567")
        r.add_phone("0501234567")
        assert len(r.phones) == 1

    def test_remove_phone(self):
        r = Record("John")
        r.add_phone("0501234567")
        r.remove_phone("0501234567")
        assert len(r.phones) == 0

    def test_remove_missing_phone_raises(self):
        r = Record("John")
        with pytest.raises(ValueError, match="not found"):
            r.remove_phone("0501234567")

    def test_edit_phone(self):
        r = Record("John")
        r.add_phone("0501234567")
        r.edit_phone("0501234567", "0509876543")
        assert Phone("0501234567") not in r.phones
        assert Phone("0509876543") in r.phones

    def test_edit_missing_phone_raises(self):
        r = Record("John")
        with pytest.raises(ValueError, match="not found"):
            r.edit_phone("0501234567", "0509876543")

    def test_find_phone_found(self):
        r = Record("John")
        r.add_phone("0501234567")
        assert r.find_phone("0501234567") == Phone("0501234567")

    def test_find_phone_not_found(self):
        r = Record("John")
        assert r.find_phone("0501234567") is None

    def test_phones_returns_frozen_copy(self):
        r = Record("John")
        r.add_phone("0501234567")
        phones = r.phones
        assert isinstance(phones, frozenset)

    def test_birthday_initially_none(self):
        r = Record("John")
        assert r.birthday is None

    def test_add_birthday(self):
        r = Record("John")
        r.add_birthday("25.12.1990")
        assert r.birthday is not None
        assert r.birthday.value == date(1990, 12, 25)

    def test_add_birthday_overwrites(self):
        r = Record("John")
        r.add_birthday("25.12.1990")
        r.add_birthday("01.01.2000")
        assert r.birthday.value == date(2000, 1, 1)

    def test_repr(self):
        r = Record("John")
        result = repr(r)
        assert "Record(" in result
        assert "Name('John')" in result
