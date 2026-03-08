"""CLI integration tests.

Tests the REPL loop end-to-end using injectable IO.
"""

import pytest

from goit_pycore_hw_08.delivery.cli.bot import IO, NO_COLOR, parse_command, run
from goit_pycore_hw_08.delivery.cli.commands import default_commands
from goit_pycore_hw_08.domain.address_book import AddressBook


def _run_session(inputs: list[str]) -> list[str]:
    """Run a bot session with pre-defined inputs, return all outputs."""
    outputs: list[str] = []
    input_iter = iter(inputs)

    def fake_input(_prompt: str) -> str:
        try:
            return next(input_iter)
        except StopIteration:
            raise EOFError

    run(
        identity="TestBot",
        book=AddressBook(),
        io=IO(input_fn=fake_input, output_fn=outputs.append, theme=NO_COLOR),
        commands=default_commands(),
    )
    return outputs


class TestParseCommand:
    def test_simple(self):
        assert parse_command("add John 0501234567") == ["add", "John", "0501234567"]

    def test_casefold_command(self):
        assert parse_command("ADD John 0501234567")[0] == "add"

    def test_quoted_name(self):
        assert parse_command('add "John Doe" 0501234567') == [
            "add",
            "John Doe",
            "0501234567",
        ]

    def test_empty(self):
        assert parse_command("") == []

    def test_whitespace_only(self):
        assert parse_command("   ") == []

    def test_unterminated_quote(self):
        from goit_pycore_hw_08.app.errors import BotUsageError

        with pytest.raises(BotUsageError, match="quotes"):
            parse_command('"unclosed')


class TestREPLExitPaths:
    def test_exit_command(self):
        outputs = _run_session(["exit"])
        assert outputs[0] == "Welcome to the assistant bot!"
        assert outputs[-1] == "Good bye!"

    def test_quit_command(self):
        outputs = _run_session(["quit"])
        assert outputs[-1] == "Good bye!"

    def test_eof(self):
        outputs = _run_session([])
        assert outputs[-1] == "Good bye!"


class TestCommands:
    def test_hello(self):
        outputs = _run_session(["hello", "exit"])
        assert any("Hello" in o for o in outputs)

    def test_add_and_phone(self):
        outputs = _run_session(
            [
                "add John 0501234567",
                "phone John",
                "exit",
            ]
        )
        assert any("added" in o.lower() for o in outputs)
        assert any("050 123 45 67" in o for o in outputs)

    def test_add_multiple_phones(self):
        outputs = _run_session(
            [
                "add John 0501234567",
                "add John 0509876543",
                "phone John",
                "exit",
            ]
        )
        phone_output = [
            o for o in outputs if "050 123 45 67" in o and "050 987 65 43" in o
        ]
        assert len(phone_output) == 1

    def test_change_phone(self):
        outputs = _run_session(
            [
                "add John 0501234567",
                "change John 0501234567 0509876543",
                "phone John",
                "exit",
            ]
        )
        assert any("changed" in o.lower() for o in outputs)
        assert any("050 987 65 43" in o for o in outputs)

    def test_all_sorted(self):
        outputs = _run_session(
            [
                "add Charlie 0501111111",
                "add Alice 0502222222",
                "add Bob 0503333333",
                "all",
                "exit",
            ]
        )
        all_lines = [o for o in outputs if ": 050" in o]
        names = [line.split(":")[0] for line in all_lines]
        assert names == ["Alice", "Bob", "Charlie"]

    def test_all_empty(self):
        outputs = _run_session(["all", "exit"])
        assert any("empty" in o.lower() for o in outputs)

    def test_add_birthday_and_show(self):
        outputs = _run_session(
            [
                "add John 0501234567",
                "add-birthday John 25.12.1990",
                "show-birthday John",
                "exit",
            ]
        )
        assert any("set" in o.lower() for o in outputs)
        assert "25.12.1990" in outputs

    def test_unknown_command(self):
        outputs = _run_session(["foobar", "exit"])
        assert any("unknown command" in o.lower() for o in outputs)

    def test_help(self):
        outputs = _run_session(["help", "exit"])
        assert any("commands" in o.lower() for o in outputs)

    def test_error_not_found(self):
        outputs = _run_session(["phone John", "exit"])
        assert any("not found" in o.lower() for o in outputs)

    def test_usage_error(self):
        outputs = _run_session(["add", "exit"])
        assert any("invalid usage" in o.lower() for o in outputs)
