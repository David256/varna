"""Telegram bot command models.

These models describe the bot's command menu and the scope where those
commands are shown.

See: https://core.telegram.org/bots/api#botcommand
See: https://core.telegram.org/bots/api#botcommandscope
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import ChatIdOrUsername


class VarnaBotCommand:
    """Represents a command shown in the bot's command menu."""

    def __init__(
        self,
        command: str,
        description: str,
        *,
        is_ephemeral: Optional[bool] = None,
    ) -> None:
        """Create a bot command.

        Args:
            command: Command text (1-32 lowercase letters, digits or
                underscores, without the leading ``/``).
            description: Command description (1-256 characters).
            is_ephemeral: Pass ``True`` if the command sends an ephemeral
                message visible only to its sender and the bot.

        Raises:
            ValueError: If ``command`` or ``description`` is empty.
        """
        if not command:
            raise ValueError('command must not be empty')
        if not description:
            raise ValueError('description must not be empty')

        self.command = command
        self.description = description
        self.is_ephemeral = is_ephemeral

    def to_dict(self) -> dict[str, Any]:
        """Serialize the command to its Bot API JSON representation."""
        data: dict[str, Any] = {
            'command': self.command,
            'description': self.description,
        }
        if self.is_ephemeral is not None:
            data['is_ephemeral'] = self.is_ephemeral
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class VarnaBotCommandScope:
    """Represents the scope to which bot commands are applied.

    Use one of the classmethods to build a scope, for example
    :meth:`default` for everyone or :meth:`chat` for a single chat.
    """

    DEFAULT = 'default'
    ALL_PRIVATE_CHATS = 'all_private_chats'
    ALL_GROUP_CHATS = 'all_group_chats'
    ALL_CHAT_ADMINISTRATORS = 'all_chat_administrators'
    CHAT = 'chat'
    CHAT_ADMINISTRATORS = 'chat_administrators'
    CHAT_MEMBER = 'chat_member'

    def __init__(
        self,
        type: str,
        *,
        chat_id: Optional[ChatIdOrUsername] = None,
        user_id: Optional[int] = None,
    ) -> None:
        self.type = type
        self.chat_id = chat_id
        self.user_id = user_id

    def to_dict(self) -> dict[str, Any]:
        """Serialize the scope to its Bot API JSON representation."""
        data: dict[str, Any] = {'type': self.type}
        if self.chat_id is not None:
            data['chat_id'] = self.chat_id
        if self.user_id is not None:
            data['user_id'] = self.user_id
        return data

    @classmethod
    def default(cls) -> VarnaBotCommandScope:
        """Commands shown to every user by default."""
        return cls(cls.DEFAULT)

    @classmethod
    def all_private_chats(cls) -> VarnaBotCommandScope:
        """Commands shown in every private chat."""
        return cls(cls.ALL_PRIVATE_CHATS)

    @classmethod
    def all_group_chats(cls) -> VarnaBotCommandScope:
        """Commands shown in every group and supergroup chat."""
        return cls(cls.ALL_GROUP_CHATS)

    @classmethod
    def all_chat_administrators(cls) -> VarnaBotCommandScope:
        """Commands shown to all group and supergroup administrators."""
        return cls(cls.ALL_CHAT_ADMINISTRATORS)

    @classmethod
    def chat(cls, chat_id: ChatIdOrUsername) -> VarnaBotCommandScope:
        """Commands shown in a specific chat."""
        return cls(cls.CHAT, chat_id=chat_id)

    @classmethod
    def chat_administrators(cls, chat_id: ChatIdOrUsername) -> VarnaBotCommandScope:
        """Commands shown to administrators of a specific chat."""
        return cls(cls.CHAT_ADMINISTRATORS, chat_id=chat_id)

    @classmethod
    def chat_member(
        cls,
        chat_id: ChatIdOrUsername,
        user_id: int,
    ) -> VarnaBotCommandScope:
        """Commands shown to a specific member of a chat."""
        return cls(cls.CHAT_MEMBER, chat_id=chat_id, user_id=user_id)

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'
