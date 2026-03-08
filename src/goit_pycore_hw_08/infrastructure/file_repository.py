"""Crash-safe, versioned file repository for AddressBook.

Uses JSON with an explicit schema version.  The write protocol guarantees
that a crash at any point leaves the data in a recoverable state.

File protocol
=============

Files (inside *data_dir*):

- ``address_book.json.gz``      — current (committed) data file.
- ``address_book.json.gz.new``  — in-flight file being written.
- ``address_book.lock``      — advisory lock.

Save:

1. If *current* doesn't exist, create a zero-size sentinel so that
   "no current + partially written new" can never happen.
2. Write complete data to *.new*.
3. Delete *current*.
4. Rename *.new* → *current*.

Load (with recovery):

==============  ============  ==========================================
current exists  .new exists   action
==============  ============  ==========================================
yes             no            normal — read current (0-size → empty)
yes             yes           interrupted save — delete .new, read current
no              yes           interrupted rename — rename .new, read it
no              no            first run — return empty AddressBook
==============  ============  ==========================================
"""

import fcntl
import gzip
import json
from pathlib import Path

from ..app.ports import AddressBookRepository
from ..domain.address_book import AddressBook
from ..domain.record import Record

_DEFAULT_DIR = Path("env")
_FILENAME = "address_book.json.gz"
_NEW_SUFFIX = ".new"
_LOCK_FILENAME = "address_book.lock"

_DATE_FORMAT = "%d.%m.%Y"
_CURRENT_VERSION = 1


class FileAddressBookRepository(AddressBookRepository):
    """Crash-safe, versioned JSON file adapter for ``AddressBookRepository``.

    Acquires an advisory lock on construction to prevent concurrent access.
    Call :meth:`close` when done (or use as a context manager).
    """

    def __init__(self, data_dir: Path = _DEFAULT_DIR) -> None:
        data_dir.mkdir(parents=True, exist_ok=True)
        self._current = data_dir / _FILENAME
        self._new = data_dir / (_FILENAME + _NEW_SUFFIX)
        self._lock_path = data_dir / _LOCK_FILENAME

        self._lock_fd = self._lock_path.open("w")
        try:
            fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self._lock_fd.close()
            raise RuntimeError(
                f"Cannot acquire lock on {self._lock_path}. "
                "Is another instance running?"
            ) from exc

    # -- public API ----------------------------------------------------------

    def load(self) -> AddressBook:
        """Load the address book, applying crash-recovery if needed."""
        self._recover()

        if not self._current.exists():
            return AddressBook()

        if self._current.stat().st_size == 0:
            return AddressBook()

        with gzip.open(self._current, "rt", encoding="utf-8") as f:
            data = json.load(f)
        return _deserialize(data)

    def save(self, book: AddressBook) -> None:
        """Persist the address book using the crash-safe write protocol."""
        if not self._current.exists():
            self._current.touch()

        with gzip.open(self._new, "wt", encoding="utf-8") as f:
            json.dump(_serialize(book), f, ensure_ascii=False)
        self._current.unlink()
        self._new.rename(self._current)

    def close(self) -> None:
        """Release the advisory lock."""
        if self._lock_fd is not None:
            fcntl.flock(self._lock_fd, fcntl.LOCK_UN)
            self._lock_fd.close()
            self._lock_fd = None

    # -- context manager -----------------------------------------------------

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()

    # -- recovery ------------------------------------------------------------

    def _recover(self) -> None:
        current_exists = self._current.exists()
        new_exists = self._new.exists()

        if current_exists and new_exists:
            self._new.unlink()
        elif not current_exists and new_exists:
            self._new.rename(self._current)


# -- serialization -----------------------------------------------------------


def _serialize(book: AddressBook) -> dict:
    records = []
    for record in sorted(book, key=lambda r: r.name.normalized):
        entry: dict = {"name": record.name.value}
        entry["phones"] = sorted(p.value for p in record.phones)
        if record.birthday is not None:
            entry["birthday"] = record.birthday.value.strftime(_DATE_FORMAT)
        else:
            entry["birthday"] = None
        records.append(entry)
    return {"version": _CURRENT_VERSION, "records": records}


def _deserialize(data: dict) -> AddressBook:
    version = data.get("version")
    if version != _CURRENT_VERSION:
        raise ValueError(
            f"Unsupported data version: {version} (expected {_CURRENT_VERSION})"
        )

    book = AddressBook()
    for entry in data["records"]:
        record = Record(entry["name"])
        for phone in entry["phones"]:
            record.add_phone(phone)
        if entry.get("birthday") is not None:
            record.add_birthday(entry["birthday"])
        book.add_record(record)
    return book
