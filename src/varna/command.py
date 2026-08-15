"""Telegram bot command parsing.

A command is a message whose text starts with ``/`` followed by the command
name, an optional ``@bot_username`` suffix, and optional arguments::

    /start arg1 arg2
    /start@MyBot arg1 arg2

Command names are case-insensitive and are normalized to lowercase.
"""

from __future__ import annotations

from typing import Optional


class VarnaCommand:
    """Parsed representation of a Telegram bot command.

    Attributes:
        raw_text: The original text the command was parsed from.
        command: The normalized (lowercase) command name.
        bot_username: The ``@username`` suffix of the command, if present
            (without the leading ``@``), otherwise ``None``.
        text: The text after the command part (the arguments as a string).
        args: The command arguments split on whitespace.
    """

    PREFIX = '/'

    def __init__(self, text: str) -> None:
        """Parse a command from message text.

        Args:
            text: The message text starting with ``/``.

        Raises:
            ValueError: If ``text`` is not a valid command.
        """
        if not isinstance(text, str) or not text.startswith(self.PREFIX):
            raise ValueError(f'not a command: {text!r}')

        self.raw_text = text

        # Split the command token from the rest of the text. Splitting on
        # whitespace also strips the separator and any leading whitespace.
        parts = text.split(maxsplit=1)
        token = parts[0]
        remainder = parts[1] if len(parts) > 1 else ''

        # Drop the leading prefix and optional bot username suffix.
        name = token[len(self.PREFIX):]
        bot_username: Optional[str] = None
        if '@' in name:
            name, bot_username = name.split('@', 1)

        name = name.lower()
        if not name:
            raise ValueError(f'invalid command: {text!r}')

        self.command: str = name
        self.bot_username: Optional[str] = bot_username
        self.text: str = remainder.strip()
        self.args: list[str] = self.text.split() if self.text else []

    @classmethod
    def from_text(cls, text: Optional[str]) -> Optional[VarnaCommand]:
        """Build a command from text, returning ``None`` if it is not one.

        Args:
            text: The message text to inspect.

        Returns:
            A parsed :class:`VarnaCommand`, or ``None`` when ``text`` is not
            a valid command.
        """
        if not text or not text.startswith(cls.PREFIX):
            return None

        try:
            return cls(text)
        except ValueError:
            return None

    def __str__(self) -> str:
        return self.raw_text

    def __repr__(self) -> str:
        return (
            f'{type(self).__name__}('
            f'command={self.command!r}, args={self.args!r}'
            f')'
        )
