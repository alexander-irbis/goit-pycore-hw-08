"""Tests for app.tokens and delivery.cli.bot.render_token."""

from datetime import date

from goit_pycore_hw_08.app.tokens import Span, data, info, plain_text, success
from goit_pycore_hw_08.delivery.cli.bot import NO_COLOR, Theme, render_token

# -- Factory helpers ---------------------------------------------------------


class TestSuccess:
    def test_simple_message(self):
        token = success("Contact added.")
        assert token.kind == "success"
        assert token.spans == (Span("text", "Contact added."),)

    def test_with_name_span(self):
        token = success("Phone added to ", Span("name", "John"), ".")
        assert token.kind == "success"
        assert token.spans == (
            Span("text", "Phone added to "),
            Span("name", "John"),
            Span("text", "."),
        )


class TestInfo:
    def test_simple_message(self):
        token = info("Address book is empty.")
        assert token.kind == "info"
        assert token.spans == (Span("text", "Address book is empty."),)

    def test_with_name_span(self):
        token = info("No birthday set for ", Span("name", "John"), ".")
        assert token.kind == "info"
        assert token.spans == (
            Span("text", "No birthday set for "),
            Span("name", "John"),
            Span("text", "."),
        )


class TestData:
    def test_single_span(self):
        token = data(Span("phone", "0501234567"))
        assert token.kind == "data"
        assert token.spans == (Span("phone", "0501234567"),)

    def test_multiple_spans(self):
        token = data(
            Span("name", "Alice"),
            Span("text", ": "),
            Span("phone", "0501234567"),
        )
        assert token.kind == "data"
        assert len(token.spans) == 3


class TestPlainText:
    def test_concatenates_spans(self):
        token = data(
            Span("name", "Alice"),
            Span("text", ": "),
            Span("phone", "0501234567"),
        )
        assert plain_text(token) == "Alice: 0501234567"

    def test_success_with_mixed_spans(self):
        token = success("Phone added to ", Span("name", "John"), ".")
        assert plain_text(token) == "Phone added to John."

    def test_date_value(self):
        token = data(Span("date", date(1990, 12, 25)))
        assert plain_text(token) == "1990-12-25"


# -- Rendering ---------------------------------------------------------------


_FAKE_THEME = Theme(
    header="<H>",
    command="<CMD>",
    error="<ERR>",
    success="<OK>",
    name="<N>",
    phone="<P>",
    date="<D>",
    prompt_identity="<PI>",
    prompt_symbol="<PS>",
    reset="<R>",
)


class TestRenderTokenNoColor:
    def test_success(self):
        token = success("Contact added.")
        assert render_token(token, NO_COLOR) == "Contact added."

    def test_info(self):
        token = info("Address book is empty.")
        assert render_token(token, NO_COLOR) == "Address book is empty."

    def test_data(self):
        token = data(
            Span("name", "Alice"),
            Span("text", ": "),
            Span("phone", "0501234567"),
        )
        assert render_token(token, NO_COLOR) == "Alice: 050 123 45 67"


class TestRenderTokenThemed:
    def test_success_plain_text(self):
        token = success("Contact added.")
        result = render_token(token, _FAKE_THEME)
        assert result == "<OK>Contact added.<R>"

    def test_success_with_name(self):
        token = success("Phone added to ", Span("name", "John"), ".")
        result = render_token(token, _FAKE_THEME)
        assert result == "<OK>Phone added to <R><N>John<R><OK>.<R>"

    def test_info_no_coloring(self):
        token = info("Address book is empty.")
        result = render_token(token, _FAKE_THEME)
        assert result == "Address book is empty."

    def test_data_name_and_phone(self):
        token = data(
            Span("name", "Alice"),
            Span("text", ": "),
            Span("phone", "0501234567"),
        )
        result = render_token(token, _FAKE_THEME)
        assert result == "<N>Alice<R>: <P>050 123 45 67<R>"

    def test_data_date(self):
        token = data(Span("date", date(1990, 12, 25)))
        result = render_token(token, _FAKE_THEME)
        assert result == "<D>25.12.1990<R>"

    def test_data_date_no_color(self):
        token = data(Span("date", date(1990, 12, 25)))
        assert render_token(token, NO_COLOR) == "25.12.1990"

    def test_data_multiple_phones(self):
        token = data(
            Span("phone", "0501234567"),
            Span("text", "; "),
            Span("phone", "0509876543"),
        )
        result = render_token(token, _FAKE_THEME)
        assert result == "<P>050 123 45 67<R>; <P>050 987 65 43<R>"
