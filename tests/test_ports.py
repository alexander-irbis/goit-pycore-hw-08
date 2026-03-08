import pytest

from goit_pycore_hw_08.app.ports import AddressBookRepository
from goit_pycore_hw_08.domain.address_book import AddressBook
from goit_pycore_hw_08.domain.record import Record


class TestAddressBookRepositoryContract:
    def test_cannot_instantiate_abstract(self):
        with pytest.raises(TypeError):
            AddressBookRepository()

    def test_partial_implementation_raises(self):
        class OnlyLoad(AddressBookRepository):
            def load(self) -> AddressBook:
                return AddressBook()

        with pytest.raises(TypeError):
            OnlyLoad()

    def test_round_trip(self):
        """A trivial in-memory adapter proves the contract works."""

        class InMemoryRepo(AddressBookRepository):
            def __init__(self) -> None:
                self._data: AddressBook | None = None

            def load(self) -> AddressBook:
                return self._data if self._data is not None else AddressBook()

            def save(self, book: AddressBook) -> None:
                self._data = book

        repo = InMemoryRepo()

        # Empty on first load
        book = repo.load()
        assert len(book) == 0

        # Populate and save
        r = Record("Alice")
        r.add_phone("0501234567")
        r.add_birthday("25.12.1990")
        book.add_record(r)
        repo.save(book)

        # Load returns same data
        loaded = repo.load()
        assert len(loaded) == 1
        rec = loaded.find("Alice")
        assert rec is not None
        assert rec.name.value == "Alice"
