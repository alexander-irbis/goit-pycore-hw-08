import gzip
import json
from datetime import date
from pathlib import Path

import pytest

from goit_pycore_hw_08.domain.address_book import AddressBook
from goit_pycore_hw_08.domain.fields import Phone
from goit_pycore_hw_08.domain.record import Record
from goit_pycore_hw_08.infrastructure.file_repository import (
    FileAddressBookRepository,
)


def _make_book() -> AddressBook:
    book = AddressBook()
    r = Record("Alice")
    r.add_phone("0501234567")
    r.add_phone("0509876543")
    r.add_birthday("25.12.1990")
    book.add_record(r)

    r2 = Record("Bob")
    r2.add_phone("0501111111")
    book.add_record(r2)
    return book


class TestFileAddressBookRepository:
    def test_load_returns_empty_on_first_run(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            book = repo.load()
            assert len(book) == 0

    def test_round_trip(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            repo.save(_make_book())
            loaded = repo.load()

        assert len(loaded) == 2
        alice = loaded.find("Alice")
        assert alice is not None
        assert alice.name.value == "Alice"
        assert Phone("0501234567") in alice.phones
        assert Phone("0509876543") in alice.phones
        assert alice.birthday is not None
        assert alice.birthday.value == date(1990, 12, 25)

        bob = loaded.find("Bob")
        assert bob is not None
        assert bob.birthday is None

    def test_empty_book_round_trip(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            repo.save(AddressBook())
            loaded = repo.load()
            assert len(loaded) == 0

    def test_creates_directory(self, tmp_path: Path):
        nested = tmp_path / "sub" / "dir"
        with FileAddressBookRepository(nested) as repo:
            repo.save(AddressBook())
        assert nested.is_dir()

    def test_overwrite_on_second_save(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            book = AddressBook()
            book.add_record(Record("Alice"))
            repo.save(book)

            book.add_record(Record("Bob"))
            repo.save(book)

            loaded = repo.load()
            assert len(loaded) == 2

    def test_sorted_output(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            book = AddressBook()
            for name in ("Charlie", "Alice", "Bob"):
                book.add_record(Record(name))
            repo.save(book)

        with gzip.open(tmp_path / "address_book.json.gz", "rt") as f:
            data = json.load(f)
        names = [r["name"] for r in data["records"]]
        assert names == ["Alice", "Bob", "Charlie"]

    def test_version_in_output(self, tmp_path: Path):
        with FileAddressBookRepository(tmp_path) as repo:
            repo.save(AddressBook())

        with gzip.open(tmp_path / "address_book.json.gz", "rt") as f:
            data = json.load(f)
        assert data["version"] == 1


class TestRecovery:
    def test_both_files_exist_discards_new(self, tmp_path: Path):
        current = tmp_path / "address_book.json.gz"
        new = tmp_path / "address_book.json.gz.new"

        # Write valid data to current
        with gzip.open(current, "wt", encoding="utf-8") as f:
            json.dump(
                {
                    "version": 1,
                    "records": [{"name": "Alice", "phones": [], "birthday": None}],
                },
                f,
            )
        # Write something else to .new (simulating interrupted save)
        with gzip.open(new, "wt", encoding="utf-8") as f:
            json.dump(
                {
                    "version": 1,
                    "records": [{"name": "Bob", "phones": [], "birthday": None}],
                },
                f,
            )

        with FileAddressBookRepository(tmp_path) as repo:
            loaded = repo.load()

        assert len(loaded) == 1
        assert loaded.find("Alice") is not None
        assert loaded.find("Bob") is None
        assert not new.exists()

    def test_only_new_exists_promotes(self, tmp_path: Path):
        current = tmp_path / "address_book.json.gz"
        new = tmp_path / "address_book.json.gz.new"

        with gzip.open(new, "wt", encoding="utf-8") as f:
            json.dump(
                {
                    "version": 1,
                    "records": [{"name": "Alice", "phones": [], "birthday": None}],
                },
                f,
            )

        with FileAddressBookRepository(tmp_path) as repo:
            loaded = repo.load()

        assert len(loaded) == 1
        assert loaded.find("Alice") is not None
        assert current.exists()
        assert not new.exists()

    def test_zero_size_sentinel_returns_empty(self, tmp_path: Path):
        current = tmp_path / "address_book.json.gz"
        current.touch()

        with FileAddressBookRepository(tmp_path) as repo:
            loaded = repo.load()
            assert len(loaded) == 0


class TestAdvisoryLock:
    def test_second_instance_raises(self, tmp_path: Path):
        repo1 = FileAddressBookRepository(tmp_path)
        try:
            with pytest.raises(RuntimeError, match="another instance"):
                FileAddressBookRepository(tmp_path)
        finally:
            repo1.close()

    def test_lock_released_after_close(self, tmp_path: Path):
        repo1 = FileAddressBookRepository(tmp_path)
        repo1.close()

        repo2 = FileAddressBookRepository(tmp_path)
        repo2.close()
