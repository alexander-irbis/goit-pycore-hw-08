from datetime import date, datetime

_FORMAT = "%d.%m.%Y"


class Birthday:
    """Birthday — value object.

    Constructed from a string in DD.MM.YYYY format, stores data as
    ``datetime.date``.
    """

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        try:
            parsed = datetime.strptime(value.strip(), _FORMAT).date()
        except ValueError:
            raise ValueError(
                f"Invalid date format: {value!r}, expected DD.MM.YYYY"
            ) from None
        self._value = parsed

    @property
    def value(self) -> date:
        return self._value

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Birthday):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __repr__(self) -> str:
        return f"Birthday({self._value!r})"
