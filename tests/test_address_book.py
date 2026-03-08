from datetime import date

import pytest

from goit_pycore_hw_08.domain.address_book import AddressBook
from goit_pycore_hw_08.domain.record import Record


class TestAddressBook:
    def test_empty_book(self):
        book = AddressBook()
        assert len(book) == 0

    def test_add_record(self):
        book = AddressBook()
        book.add_record(Record("John"))
        assert len(book) == 1

    def test_add_duplicate_raises(self):
        book = AddressBook()
        book.add_record(Record("John"))
        with pytest.raises(ValueError, match="already exists"):
            book.add_record(Record("John"))

    def test_add_duplicate_case_insensitive(self):
        book = AddressBook()
        book.add_record(Record("John"))
        with pytest.raises(ValueError, match="already exists"):
            book.add_record(Record("JOHN"))

    def test_find_existing(self):
        book = AddressBook()
        book.add_record(Record("John"))
        assert book.find("John") is not None
        assert book.find("John").name.value == "John"

    def test_find_case_insensitive(self):
        book = AddressBook()
        book.add_record(Record("John"))
        assert book.find("JOHN") is not None

    def test_find_missing(self):
        book = AddressBook()
        assert book.find("John") is None

    def test_delete(self):
        book = AddressBook()
        book.add_record(Record("John"))
        book.delete("John")
        assert len(book) == 0

    def test_delete_case_insensitive(self):
        book = AddressBook()
        book.add_record(Record("John"))
        book.delete("JOHN")
        assert len(book) == 0

    def test_delete_missing_raises(self):
        book = AddressBook()
        with pytest.raises(KeyError, match="not found"):
            book.delete("John")

    def test_iteration(self):
        book = AddressBook()
        book.add_record(Record("Alice"))
        book.add_record(Record("Bob"))
        names = {r.name.value for r in book}
        assert names == {"Alice", "Bob"}

    def test_len(self):
        book = AddressBook()
        book.add_record(Record("Alice"))
        book.add_record(Record("Bob"))
        book.add_record(Record("Charlie"))
        assert len(book) == 3


def _make_book(*entries: tuple[str, str]) -> AddressBook:
    """Helper: create a book from (name, birthday_str) pairs."""
    book = AddressBook()
    for name, bday in entries:
        r = Record(name)
        r.add_birthday(bday)
        book.add_record(r)
    return book


class TestGetUpcomingBirthdays:
    def test_empty_book(self):
        book = AddressBook()
        assert list(book.get_upcoming_birthdays(as_of=date(2026, 2, 6))) == []

    def test_skips_records_without_birthday(self):
        book = AddressBook()
        book.add_record(Record("John"))
        assert list(book.get_upcoming_birthdays(as_of=date(2026, 2, 6))) == []

    def test_window_and_weekend_shift(self):
        # 2026-02-06 is Friday
        book = _make_book(
            ("Alice", "06.02.1990"),  # today (Fri) -> Fri
            ("Bob", "07.02.1991"),  # Sat -> Mon
            ("Carol", "08.02.1992"),  # Sun -> Mon
            ("Dave", "13.02.1993"),  # exactly +7 -> excluded (half-open)
            ("Eve", "14.02.1994"),  # +8 -> excluded
        )
        result = sorted(
            book.get_upcoming_birthdays(as_of=date(2026, 2, 6)),
            key=lambda ub: ub.record.name.value,
        )
        assert len(result) == 3
        assert result[0].record.name.value == "Alice"
        assert result[0].congratulation_date == date(2026, 2, 6)
        assert result[1].record.name.value == "Bob"
        assert result[1].congratulation_date == date(2026, 2, 9)
        assert result[2].record.name.value == "Carol"
        assert result[2].congratulation_date == date(2026, 2, 9)

    def test_year_boundary(self):
        # 2026-12-28 is Monday
        book = _make_book(
            ("Alice", "28.12.1990"),  # today (Mon)
            ("Bob", "31.12.1991"),  # Thu
            ("Carol", "01.01.1992"),  # Fri (next year)
            ("Dave", "03.01.1993"),  # Sun -> Mon 2027-01-04
        )
        result = sorted(
            book.get_upcoming_birthdays(as_of=date(2026, 12, 28)),
            key=lambda ub: ub.record.name.value,
        )
        assert len(result) == 4
        assert result[0].congratulation_date == date(2026, 12, 28)
        assert result[1].congratulation_date == date(2026, 12, 31)
        assert result[2].congratulation_date == date(2027, 1, 1)
        assert result[3].congratulation_date == date(2027, 1, 4)

    def test_leap_day_non_leap_year(self):
        # 2025 is not a leap year; Feb 29 -> Mar 1 (Sat) -> Mon Mar 3
        book = _make_book(("Leap", "29.02.1992"))
        result = list(book.get_upcoming_birthdays(as_of=date(2025, 2, 25)))
        assert len(result) == 1
        assert result[0].congratulation_date == date(2025, 3, 3)

    def test_leap_day_leap_year(self):
        # 2024 is a leap year; Feb 29 is Thursday -> no shift
        book = _make_book(("Leap", "29.02.1992"))
        result = list(book.get_upcoming_birthdays(as_of=date(2024, 2, 25)))
        assert len(result) == 1
        assert result[0].congratulation_date == date(2024, 2, 29)

    def test_returns_iterator(self):
        book = _make_book(("Alice", "06.02.1990"))
        result = book.get_upcoming_birthdays(as_of=date(2026, 2, 6))
        assert hasattr(result, "__next__")

    def test_custom_days_window(self):
        book = _make_book(
            ("Alice", "06.02.1990"),  # today
            ("Bob", "08.02.1991"),  # +2 -> excluded with days=2
        )
        result = list(book.get_upcoming_birthdays(days=2, as_of=date(2026, 2, 6)))
        assert len(result) == 1
        assert result[0].record.name.value == "Alice"
