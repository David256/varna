"""Telegram inline keyboard helpers.

These classes make it easy to build inline keyboards and serialize them to
the JSON payloads accepted by the Bot API.

Reference: https://core.telegram.org/bots/api#inlinekeyboardmarkup
"""

from __future__ import annotations

from typing import Any, Iterable, Optional


class InlineKeyboardButton:
    """Represents one button of an inline keyboard."""

    _FIELDS = (
        'callback_data',
        'url',
        'web_app',
        'login_url',
        'switch_inline_query',
        'switch_inline_query_current_chat',
        'switch_inline_query_chosen_chat',
        'copy_text',
        'callback_game',
        'pay',
    )

    def __init__(
        self,
        text: str,
        *,
        callback_data: Optional[str] = None,
        url: Optional[str] = None,
        web_app: Optional[dict[str, Any]] = None,
        login_url: Optional[dict[str, Any]] = None,
        switch_inline_query: Optional[str] = None,
        switch_inline_query_current_chat: Optional[str] = None,
        switch_inline_query_chosen_chat: Optional[dict[str, Any]] = None,
        copy_text: Optional[dict[str, Any]] = None,
        callback_game: Optional[Any] = None,
        pay: Optional[bool] = None,
    ) -> None:
        """Create an inline keyboard button.

        Args:
            text: The label shown on the button.
            callback_data: Data sent back in a callback query when pressed.
            url: URL opened when pressed.
            web_app: Web App info to launch when pressed.
            login_url: Login URL info.
            switch_inline_query: Inline query to switch to.
            switch_inline_query_current_chat: Inline query for the current chat.
            switch_inline_query_chosen_chat: Inline query for a chosen chat.
            copy_text: Copy text button payload.
            callback_game: Callback game payload.
            pay: Whether this is a payment button.

        Raises:
            ValueError: If ``text`` is empty.
        """
        if not text:
            raise ValueError('button text must not be empty')

        self.text = text
        self.callback_data = callback_data
        self.url = url
        self.web_app = web_app
        self.login_url = login_url
        self.switch_inline_query = switch_inline_query
        self.switch_inline_query_current_chat = switch_inline_query_current_chat
        self.switch_inline_query_chosen_chat = switch_inline_query_chosen_chat
        self.copy_text = copy_text
        self.callback_game = callback_game
        self.pay = pay

    def to_dict(self) -> dict[str, Any]:
        """Serialize the button to its Bot API JSON representation."""
        data: dict[str, Any] = {'text': self.text}
        for field in self._FIELDS:
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InlineKeyboardMarkup:
    """An inline keyboard made of rows of buttons."""

    def __init__(
        self,
        inline_keyboard: Optional[Iterable[Iterable[InlineKeyboardButton]]] = None,
    ) -> None:
        """Wrap an iterable of button rows.

        Args:
            inline_keyboard: Iterable of rows; each row is an iterable of
                :class:`InlineKeyboardButton` instances.
        """
        self.inline_keyboard: list[list[InlineKeyboardButton]] = [
            list(row) for row in (inline_keyboard or [])
        ]

    @classmethod
    def from_grid(
        cls,
        buttons: Iterable[InlineKeyboardButton],
        *,
        columns: int = 1,
    ) -> InlineKeyboardMarkup:
        """Arrange ``buttons`` in rows with ``columns`` buttons each.

        Raises:
            ValueError: If ``columns`` is less than 1.
        """
        if columns < 1:
            raise ValueError('columns must be at least 1')

        buttons = list(buttons)
        rows = [
            buttons[index:index + columns]
            for index in range(0, len(buttons), columns)
        ]
        return cls(rows)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the keyboard to its Bot API JSON representation."""
        return {
            'inline_keyboard': [
                [button.to_dict() for button in row]
                for row in self.inline_keyboard
            ]
        }

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class InlineKeyboardBuilder:
    """Fluent helper to build an :class:`InlineKeyboardMarkup`.

    Example:
        InlineKeyboardBuilder() \\
            .row(button('Yes', callback_data='yes'),
                 button('No', callback_data='no')) \\
            .row(button('Cancel', callback_data='cancel')) \\
            .build()
    """

    def __init__(self) -> None:
        self._rows: list[list[InlineKeyboardButton]] = []

    def row(self, *buttons: InlineKeyboardButton) -> InlineKeyboardBuilder:
        """Start a new row with the given buttons."""
        self._rows.append(list(buttons))
        return self

    def add(self, *buttons: InlineKeyboardButton) -> InlineKeyboardBuilder:
        """Append buttons to the current (last) row."""
        if not self._rows:
            self._rows.append([])
        self._rows[-1].extend(buttons)
        return self

    def column(self, *buttons: InlineKeyboardButton) -> InlineKeyboardBuilder:
        """Place every button on its own row."""
        for button in buttons:
            self._rows.append([button])
        return self

    def build(self) -> InlineKeyboardMarkup:
        """Return the built keyboard."""
        return InlineKeyboardMarkup(self._rows)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the built keyboard directly."""
        return self.build().to_dict()

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._rows!r})'


def button(
    text: str,
    *,
    callback_data: Optional[str] = None,
    url: Optional[str] = None,
    **kwargs: Any,
) -> InlineKeyboardButton:
    """Create an :class:`InlineKeyboardButton`.

    Args:
        text: The label shown on the button.
        callback_data: Data sent back in a callback query when pressed.
        url: URL opened when pressed.
        **kwargs: Any other field accepted by
            :class:`InlineKeyboardButton`.
    """
    return InlineKeyboardButton(
        text,
        callback_data=callback_data,
        url=url,
        **kwargs,
    )


def keyboard() -> InlineKeyboardBuilder:
    """Return a new :class:`InlineKeyboardBuilder`."""
    return InlineKeyboardBuilder()
