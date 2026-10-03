"""Telegram chat model.

See: https://core.telegram.org/bots/api#chat
"""

from typing import Any, Optional

from .base import VarnaObject


class VarnaChat(VarnaObject):
    """Represents a chat."""

    TYPE_PRIVATE = 'private'
    TYPE_GROUP = 'group'
    TYPE_SUPERGROUP = 'supergroup'
    TYPE_CHANNEL = 'channel'

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)

        # Required fields.
        self.id: int = data['id']
        self.type: str = data['type']

        # Optional fields.
        self.title: Optional[str] = data.get('title')
        self.username: Optional[str] = data.get('username')
        self.first_name: Optional[str] = data.get('first_name')
        self.last_name: Optional[str] = data.get('last_name')
        self.is_forum: Optional[bool] = data.get('is_forum')
        self.is_direct_messages: Optional[bool] = data.get(
            'is_direct_messages'
        )

    @property
    def full_name(self) -> str:
        """Return the most descriptive name available for the chat."""
        if self.title:
            return self.title

        names = [name for name in (self.first_name, self.last_name) if name]
        if names:
            return ' '.join(names)

        return str(self.id)

    @property
    def is_private(self) -> bool:
        """True if this is a private chat."""
        return self.type == self.TYPE_PRIVATE

    @property
    def is_group(self) -> bool:
        """True if this is a group chat."""
        return self.type == self.TYPE_GROUP

    @property
    def is_supergroup(self) -> bool:
        """True if this is a supergroup chat."""
        return self.type == self.TYPE_SUPERGROUP

    @property
    def is_channel(self) -> bool:
        """True if this is a channel."""
        return self.type == self.TYPE_CHANNEL

    def __str__(self) -> str:
        return self.full_name
