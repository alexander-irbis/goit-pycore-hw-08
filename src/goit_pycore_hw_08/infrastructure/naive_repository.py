import pickle
from pathlib import Path

from ..app.ports import AddressBookRepository
from ..domain.address_book import AddressBook

_DEFAULT_DIR = Path("env")
_FILENAME = "address_book.pkl"


class NaiveAddressBookRepository(AddressBookRepository):
    """Naive pickle-based adapter for ``AddressBookRepository``.

    Stores the entire ``AddressBook`` as a single pickle file inside
    *data_dir*.  The directory is created lazily on the first ``save()``.

    Called "naive" because it serializes the domain object graph directly,
    which couples the on-disk format to the in-memory class layout.
    See README for the full list of trade-offs.
    """

    def __init__(self, data_dir: Path = _DEFAULT_DIR) -> None:
        self._path = data_dir / _FILENAME

    def load(self) -> AddressBook:
        """Load the address book from a pickle file.

        Return an empty ``AddressBook`` if the file does not exist.
        """
        if not self._path.exists():
            return AddressBook()
        return pickle.loads(self._path.read_bytes())

    def save(self, book: AddressBook) -> None:
        """Persist the address book as a pickle file."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_bytes(pickle.dumps(book))
