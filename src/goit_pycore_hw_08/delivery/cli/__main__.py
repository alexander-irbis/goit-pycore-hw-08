"""Entry point: ``python -m goit_pycore_hw_08.delivery.cli``."""

import argparse

from ...domain.address_book import AddressBook
from .bot import IO, make_theme, run
from .commands import default_commands


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="assistant_bot",
        description="Interactive assistant bot.",
    )
    parser.add_argument(
        "--no-color", action="store_true", help="Disable ANSI colors in output."
    )
    args = parser.parse_args()

    run(
        identity="SapiBot",
        book=AddressBook(),
        io=IO(input_fn=input, output_fn=print, theme=make_theme(not args.no_color)),
        commands=default_commands(),
    )


if __name__ == "__main__":
    main()
