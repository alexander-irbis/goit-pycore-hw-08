from collections.abc import Iterator
from datetime import date, timedelta
from typing import NamedTuple

from .fields import Name
from .record import Record


class UpcomingBirthday(NamedTuple):
    record: Record
    congratulation_date: date


def _birthday_for_year(birthday: date, year: int) -> date:
    """Return the birthday occurrence for a given year.

    Leap-day birthdays (Feb 29) fall back to Mar 1 in non-leap years.
    """
    try:
        return birthday.replace(year=year)
    except ValueError:
        if birthday.month == 2 and birthday.day == 29:
            return birthday.replace(year=year, month=3, day=1)
        raise


def _shift_to_weekday(d: date) -> date:
    """Shift a weekend date to the next Monday."""
    weekday = d.weekday()
    if weekday == 5:
        return d + timedelta(days=2)
    if weekday == 6:
        return d + timedelta(days=1)
    return d


class AddressBook:
    """Address book — aggregate root.

    Stores records keyed by normalized contact name.
    """

    def __init__(self) -> None:
        self._records: dict[str, Record] = {}

    def add_record(self, record: Record) -> None:
        key = record.name.normalized
        if key in self._records:
            raise ValueError(f"Record {record.name.value!r} already exists")
        self._records[key] = record

    def find(self, name: str) -> Record | None:
        return self._records.get(Name.normalize(name))

    def delete(self, name: str) -> None:
        key = Name.normalize(name)
        if key not in self._records:
            raise KeyError(f"Record {name!r} not found")
        del self._records[key]

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self) -> Iterator[Record]:
        return iter(self._records.values())

    def get_upcoming_birthdays(
        self,
        *,
        days: int = 7,
        as_of: date | None = None,
    ) -> Iterator[UpcomingBirthday]:
        """Yield records whose birthdays fall within the next *days* days.

        Window semantics: ``[as_of, as_of + days)`` (half-open).
        Weekend congratulation dates are shifted to the next Monday.
        Records without a birthday are silently skipped.
        """
        today = as_of if as_of is not None else date.today()
        window_end = today + timedelta(days=days)
        year = today.year

        for record in self._records.values():
            if record.birthday is None:
                continue

            bday = record.birthday.value
            congrat = _birthday_for_year(bday, year)

            if congrat < today:
                congrat = _birthday_for_year(bday, year + 1)

            if congrat < window_end:
                yield UpcomingBirthday(record, _shift_to_weekday(congrat))

    def __repr__(self) -> str:
        return f"AddressBook({list(self._records.values())!r})"
