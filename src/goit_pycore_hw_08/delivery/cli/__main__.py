"""Entry point: ``python -m goit_pycore_hw_08.delivery.cli``."""

import argparse
from pathlib import Path

from ...infrastructure.file_repository import FileAddressBookRepository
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
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("env"),
        help="Directory for persistent data (default: ./env).",
    )
    args = parser.parse_args()

    with FileAddressBookRepository(args.data_dir) as repo:
        book = repo.load()

        run(
            identity="SapiBot",
            book=book,
            io=IO(input_fn=input, output_fn=print, theme=make_theme(not args.no_color)),
            commands=default_commands(),
            on_change=lambda: repo.save(book),
        )


if __name__ == "__main__":
    main()
