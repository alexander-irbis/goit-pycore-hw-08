from datetime import date

import pytest

from goit_pycore_hw_08.domain.fields import Birthday, Name, Phone


class TestName:
    def test_stores_original_value(self):
        n = Name("John Doe")
        assert n.value == "John Doe"

    def test_strips_whitespace(self):
        n = Name("  Alice  ")
        assert n.value == "Alice"

    def test_normalized_is_lowercase(self):
        n = Name("John Doe")
        assert n.normalized == "john doe"

    def test_equality_case_insensitive(self):
        assert Name("John") == Name("john")
        assert Name("ALICE") == Name("alice")

    def test_inequality(self):
        assert Name("John") != Name("Jane")

    def test_hash_matches_equality(self):
        assert hash(Name("John")) == hash(Name("JOHN"))

    def test_usable_as_dict_key(self):
        d = {Name("John"): 1}
        assert d[Name("JOHN")] == 1

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            Name("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            Name("   ")

    def test_repr(self):
        assert repr(Name("John")) == "Name('John')"

    def test_normalize_strips_and_casefolds(self):
        assert Name.normalize("  John Doe  ") == "john doe"

    def test_normalize_casefold_vs_lower(self):
        assert Name.normalize("Straße") == "strasse"


class TestPhone:
    def test_valid_10_digits(self):
        p = Phone("0501234567")
        assert p.value == "0501234567"

    def test_strips_whitespace(self):
        p = Phone("  0501234567  ")
        assert p.value == "0501234567"

    def test_too_short_raises(self):
        with pytest.raises(ValueError, match="exactly 10 digits"):
            Phone("12345")

    def test_too_long_raises(self):
        with pytest.raises(ValueError, match="exactly 10 digits"):
            Phone("12345678901")

    def test_non_digits_raises(self):
        with pytest.raises(ValueError, match="exactly 10 digits"):
            Phone("050-123-45")

    def test_equality(self):
        assert Phone("0501234567") == Phone("0501234567")

    def test_inequality(self):
        assert Phone("0501234567") != Phone("0509876543")

    def test_hash_matches_equality(self):
        assert hash(Phone("0501234567")) == hash(Phone("0501234567"))

    def test_usable_in_set(self):
        s = {Phone("0501234567"), Phone("0501234567")}
        assert len(s) == 1

    def test_repr(self):
        assert repr(Phone("0501234567")) == "Phone('0501234567')"


class TestBirthday:
    def test_valid_date(self):
        b = Birthday("25.12.1990")
        assert b.value == date(1990, 12, 25)

    def test_strips_whitespace(self):
        b = Birthday("  25.12.1990  ")
        assert b.value == date(1990, 12, 25)

    def test_invalid_format_dash(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            Birthday("1990-12-25")

    def test_invalid_format_slash(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            Birthday("25/12/1990")

    def test_invalid_date(self):
        with pytest.raises(ValueError, match="Invalid date format"):
            Birthday("32.13.1990")

    def test_equality(self):
        assert Birthday("25.12.1990") == Birthday("25.12.1990")

    def test_inequality(self):
        assert Birthday("25.12.1990") != Birthday("01.01.2000")

    def test_hash_matches_equality(self):
        assert hash(Birthday("25.12.1990")) == hash(Birthday("25.12.1990"))

    def test_repr(self):
        assert repr(Birthday("25.12.1990")) == "Birthday(datetime.date(1990, 12, 25))"
