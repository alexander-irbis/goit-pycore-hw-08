from abc import ABC, abstractmethod

from ..domain.address_book import AddressBook


class AddressBookRepository(ABC):
    """Abstract repository port for persisting and loading the address book.

    Concrete adapters (pickle, JSON, database, etc.) implement this interface
    and live in the infrastructure layer.
    """

    @abstractmethod
    def load(self) -> AddressBook:
        """Load the address book from storage.

        Return an empty ``AddressBook`` if nothing has been saved yet.
        """

    @abstractmethod
    def save(self, book: AddressBook) -> None:
        """Persist the address book to storage."""
