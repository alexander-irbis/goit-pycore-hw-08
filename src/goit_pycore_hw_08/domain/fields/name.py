class Name:
    """Contact name — value object.

    Stores the original user-entered name and provides a normalized form
    for case-insensitive lookups.
    """

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Name cannot be empty")
        self._value = stripped

    @property
    def value(self) -> str:
        return self._value

    @property
    def normalized(self) -> str:
        return Name.normalize(self._value)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Name):
            return NotImplemented
        return self.normalized == other.normalized

    def __hash__(self) -> int:
        return hash(self.normalized)

    @staticmethod
    def normalize(raw: str) -> str:
        """Normalize a raw name string for case-insensitive lookups."""
        return raw.strip().casefold()

    def __repr__(self) -> str:
        return f"Name({self._value!r})"
