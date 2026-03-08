from datetime import date
from pathlib import Path

from goit_pycore_hw_08.domain.address_book import AddressBook
from goit_pycore_hw_08.domain.fields import Phone
from goit_pycore_hw_08.domain.record import Record
from goit_pycore_hw_08.infrastructure.pickle_repository import (
    PickleAddressBookRepository,
)


class TestPickleAddressBookRepository:
    def test_load_returns_empty_when_no_file(self, tmp_path: Path):
        repo = PickleAddressBookRepository(tmp_path)
        book = repo.load()
        assert len(book) == 0

    def test_round_trip(self, tmp_path: Path):
        repo = PickleAddressBookRepository(tmp_path)

        book = AddressBook()
        r = Record("Alice")
        r.add_phone("0501234567")
        r.add_phone("0509876543")
        r.add_birthday("25.12.1990")
        book.add_record(r)
        repo.save(book)

        loaded = repo.load()
        assert len(loaded) == 1
        rec = loaded.find("Alice")
        assert rec is not None
        assert rec.name.value == "Alice"
        assert Phone("0501234567") in rec.phones
        assert Phone("0509876543") in rec.phones
        assert rec.birthday is not None
        assert rec.birthday.value == date(1990, 12, 25)

    def test_creates_directory_on_save(self, tmp_path: Path):
        nested = tmp_path / "sub" / "dir"
        repo = PickleAddressBookRepository(nested)
        repo.save(AddressBook())
        assert nested.is_dir()

    def test_overwrite_on_second_save(self, tmp_path: Path):
        repo = PickleAddressBookRepository(tmp_path)

        book = AddressBook()
        book.add_record(Record("Alice"))
        repo.save(book)

        book.add_record(Record("Bob"))
        repo.save(book)

        loaded = repo.load()
        assert len(loaded) == 2

    def test_multiple_records(self, tmp_path: Path):
        repo = PickleAddressBookRepository(tmp_path)

        book = AddressBook()
        for name in ("Alice", "Bob", "Charlie"):
            r = Record(name)
            r.add_phone("0501111111")
            book.add_record(r)
        repo.save(book)

        loaded = repo.load()
        assert len(loaded) == 3
        assert loaded.find("Bob") is not None
