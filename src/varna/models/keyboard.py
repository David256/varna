"""Telegram keyboard helpers.

These classes make it easy to build inline and reply keyboards and serialize
them to the JSON payloads accepted by the Bot API.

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


class KeyboardButton:
    """Represents one button of a reply keyboard."""

    _FIELDS = (
        'icon_custom_emoji_id',
        'style',
        'request_users',
        'request_chat',
        'request_managed_bot',
        'request_contact',
        'request_location',
        'request_poll',
        'web_app',
    )

    def __init__(
        self,
        text: str,
        *,
        icon_custom_emoji_id: Optional[str] = None,
        style: Optional[str] = None,
        request_users: Optional[dict[str, Any]] = None,
        request_chat: Optional[dict[str, Any]] = None,
        request_managed_bot: Optional[dict[str, Any]] = None,
        request_contact: Optional[bool] = None,
        request_location: Optional[bool] = None,
        request_poll: Optional[dict[str, Any]] = None,
        web_app: Optional[dict[str, Any]] = None,
    ) -> None:
        """Create a reply keyboard button.

        Args:
            text: The text shown on the button.
            icon_custom_emoji_id: Optional custom emoji id.
            style: Optional button style ('danger', 'success' or 'primary').
            request_users: Optional request-users payload.
            request_chat: Optional request-chat payload.
            request_managed_bot: Optional request-managed-bot payload.
            request_contact: Whether to request the user's phone number.
            request_location: Whether to request the user's location.
            request_poll: Optional request-poll payload.
            web_app: Optional Web App info.

        Raises:
            ValueError: If ``text`` is empty.
        """
        if not text:
            raise ValueError('button text must not be empty')

        self.text = text
        self.icon_custom_emoji_id = icon_custom_emoji_id
        self.style = style
        self.request_users = request_users
        self.request_chat = request_chat
        self.request_managed_bot = request_managed_bot
        self.request_contact = request_contact
        self.request_location = request_location
        self.request_poll = request_poll
        self.web_app = web_app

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


class ReplyKeyboardMarkup:
    """A custom reply keyboard made of rows of buttons."""

    def __init__(
        self,
        keyboard: Optional[Iterable[Iterable[KeyboardButton]]] = None,
        *,
        is_persistent: Optional[bool] = None,
        resize_keyboard: Optional[bool] = None,
        one_time_keyboard: Optional[bool] = None,
        input_field_placeholder: Optional[str] = None,
        selective: Optional[bool] = None,
        force_reply: Optional[bool] = None,
    ) -> None:
        """Wrap an iterable of button rows.

        Args:
            keyboard: Iterable of rows; each row is an iterable of
                :class:`KeyboardButton` instances.
            is_persistent: Always show the keyboard when the regular keyboard
                is hidden.
            resize_keyboard: Resize the keyboard vertically for optimal fit.
            one_time_keyboard: Hide the keyboard as soon as it's been used.
            input_field_placeholder: Placeholder shown in the input field.
            selective: Show the keyboard to specific users only.
            force_reply: Show the reply interface to the user.
        """
        self.keyboard: list[list[KeyboardButton]] = [
            list(row) for row in (keyboard or [])
        ]
        self.is_persistent = is_persistent
        self.resize_keyboard = resize_keyboard
        self.one_time_keyboard = one_time_keyboard
        self.input_field_placeholder = input_field_placeholder
        self.selective = selective
        self.force_reply = force_reply

    @classmethod
    def from_grid(
        cls,
        buttons: Iterable[KeyboardButton],
        *,
        columns: int = 1,
    ) -> ReplyKeyboardMarkup:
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
        data: dict[str, Any] = {
            'keyboard': [
                [button.to_dict() for button in row]
                for row in self.keyboard
            ]
        }
        for field in (
            'is_persistent',
            'resize_keyboard',
            'one_time_keyboard',
            'input_field_placeholder',
            'selective',
            'force_reply',
        ):
            value = getattr(self, field)
            if value is not None:
                data[field] = value
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class ReplyKeyboardRemove:
    """Removes the current custom keyboard."""

    def __init__(self, *, selective: Optional[bool] = None) -> None:
        """Create a keyboard-removal payload.

        Args:
            selective: Remove the keyboard for specific users only.
        """
        self.selective = selective

    def to_dict(self) -> dict[str, Any]:
        """Serialize the payload to its Bot API JSON representation."""
        data: dict[str, Any] = {'remove_keyboard': True}
        if self.selective is not None:
            data['selective'] = self.selective
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class ForceReply:
    """Shows a reply interface to the user."""

    def __init__(
        self,
        *,
        input_field_placeholder: Optional[str] = None,
        selective: Optional[bool] = None,
    ) -> None:
        """Create a force-reply payload.

        Args:
            input_field_placeholder: Placeholder shown in the input field.
            selective: Force reply from specific users only.
        """
        self.input_field_placeholder = input_field_placeholder
        self.selective = selective

    def to_dict(self) -> dict[str, Any]:
        """Serialize the payload to its Bot API JSON representation."""
        data: dict[str, Any] = {'force_reply': True}
        if self.input_field_placeholder is not None:
            data['input_field_placeholder'] = self.input_field_placeholder
        if self.selective is not None:
            data['selective'] = self.selective
        return data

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
