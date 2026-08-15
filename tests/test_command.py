"""Tests for the command parser (offline parsing)."""

import pytest

from varna.command import VarnaCommand


class TestVarnaCommand:
    def test_bare_command(self):
        cmd = VarnaCommand('/start')

        assert cmd.command == 'start'
        assert cmd.args == []
        assert cmd.text == ''
        assert cmd.bot_username is None
        assert cmd.raw_text == '/start'

    def test_command_with_args(self):
        cmd = VarnaCommand('/start arg1 arg2')

        assert cmd.command == 'start'
        assert cmd.args == ['arg1', 'arg2']
        assert cmd.text == 'arg1 arg2'

    def test_command_with_bot_username(self):
        cmd = VarnaCommand('/start@MyBot arg1')

        assert cmd.command == 'start'
        assert cmd.bot_username == 'MyBot'
        assert cmd.args == ['arg1']

    def test_command_with_bot_username_no_args(self):
        cmd = VarnaCommand('/start@MyBot')

        assert cmd.command == 'start'
        assert cmd.bot_username == 'MyBot'
        assert cmd.args == []
        assert cmd.text == ''

    def test_command_name_is_lowercased(self):
        cmd = VarnaCommand('/START Arg')

        assert cmd.command == 'start'
        assert cmd.args == ['Arg']

    def test_command_name_and_username_lowercased(self):
        cmd = VarnaCommand('/Start@MyBot arg')

        assert cmd.command == 'start'
        assert cmd.bot_username == 'MyBot'

    def test_extra_whitespace_between_args_is_preserved_in_text(self):
        cmd = VarnaCommand('/start  arg1   arg2')

        assert cmd.args == ['arg1', 'arg2']
        assert cmd.text == 'arg1   arg2'

    def test_trailing_whitespace_is_stripped(self):
        cmd = VarnaCommand('/start arg1   ')

        assert cmd.args == ['arg1']
        assert cmd.text == 'arg1'

    @pytest.mark.parametrize(
        'text',
        [
            'hello',
            '',
            '/',
            '/ start',
            '/@MyBot',
        ],
    )
    def test_invalid_command_raises(self, text):
        with pytest.raises(ValueError):
            VarnaCommand(text)

    def test_non_string_raises(self):
        with pytest.raises(ValueError):
            VarnaCommand(123)  # type: ignore[arg-type]


class TestVarnaCommandFromText:
    def test_valid_command(self):
        cmd = VarnaCommand.from_text('/start arg1')

        assert cmd is not None
        assert cmd.command == 'start'
        assert cmd.args == ['arg1']

    def test_plain_text_returns_none(self):
        assert VarnaCommand.from_text('hello') is None

    def test_empty_text_returns_none(self):
        assert VarnaCommand.from_text('') is None

    def test_none_returns_none(self):
        assert VarnaCommand.from_text(None) is None

    def test_malformed_command_returns_none(self):
        assert VarnaCommand.from_text('/') is None
        assert VarnaCommand.from_text('/@MyBot') is None


class TestVarnaCommandRepr:
    def test_str_returns_raw_text(self):
        assert str(VarnaCommand('/start arg')) == '/start arg'

    def test_repr_contains_command_and_args(self):
        text = repr(VarnaCommand('/start arg'))
        assert 'start' in text
        assert "['arg']" in text
