from .fields import Birthday, Name, Phone


class Record:
    """Contact record — entity.

    Identity is determined by the contact name.  Holds a mutable set of
    phone numbers and an optional birthday.
    """

    def __init__(self, name: str) -> None:
        self._name = Name(name)
        self._phones: set[Phone] = set()
        self._birthday: Birthday | None = None

    @property
    def name(self) -> Name:
        return self._name

    @property
    def phones(self) -> frozenset[Phone]:
        return frozenset(self._phones)

    def add_phone(self, phone: str) -> None:
        self._phones.add(Phone(phone))

    def remove_phone(self, phone: str) -> None:
        target = Phone(phone)
        if target not in self._phones:
            raise ValueError(f"Phone {phone!r} not found in record")
        self._phones.discard(target)

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        self.remove_phone(old_phone)
        self.add_phone(new_phone)

    def find_phone(self, phone: str) -> Phone | None:
        target = Phone(phone)
        if target in self._phones:
            return target
        return None

    @property
    def birthday(self) -> Birthday | None:
        return self._birthday

    def add_birthday(self, birthday: str) -> None:
        self._birthday = Birthday(birthday)

    def __repr__(self) -> str:
        return f"Record({self._name!r}, {self._phones!r}, {self._birthday!r})"
