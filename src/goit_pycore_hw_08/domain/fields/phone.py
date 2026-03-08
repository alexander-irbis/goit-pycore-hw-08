import re

_DIGITS_ONLY = re.compile(r"^\d{10}$")


class Phone:
    """Phone number — value object (readonly).

    Validates that the phone is exactly 10 digits and stores the
    normalized string.
    """

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        cleaned = value.strip()
        if not _DIGITS_ONLY.match(cleaned):
            raise ValueError(f"Phone must be exactly 10 digits, got {value!r}")
        self._value = cleaned

    @property
    def value(self) -> str:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Phone):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __repr__(self) -> str:
        return f"Phone({self._value!r})"
