"""Telegram user model.

See: https://core.telegram.org/bots/api#user
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from varna.client import ChatIdOrUsername, VarnaClient

from .base import VarnaObject

if TYPE_CHECKING:
    from .chat_member import VarnaChatMember


class VarnaUser(VarnaObject):
    """Represents a Telegram user or bot."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required field.
        self.id: int = data['id']

        # Optional fields.
        self.is_bot: bool = data.get('is_bot', False)
        self.first_name: Optional[str] = data.get('first_name')
        self.last_name: Optional[str] = data.get('last_name')
        self.username: Optional[str] = data.get('username')
        self.language_code: Optional[str] = data.get('language_code')
        self.is_premium: Optional[bool] = data.get('is_premium')
        self.added_to_attachment_menu: Optional[bool] = data.get(
            'added_to_attachment_menu'
        )
        self.can_join_groups: Optional[bool] = data.get('can_join_groups')
        self.can_read_all_group_messages: Optional[bool] = data.get(
            'can_read_all_group_messages'
        )
        self.supports_inline_queries: Optional[bool] = data.get(
            'supports_inline_queries'
        )
        self.can_connect_to_business: Optional[bool] = data.get(
            'can_connect_to_business'
        )
        self.has_main_web_app: Optional[bool] = data.get('has_main_web_app')

        # Object used to query this user's chat membership.
        self.client: Optional[VarnaClient] = client

    @property
    def full_name(self) -> str:
        """Return the user's full name (first name plus last name)."""
        if self.first_name and self.last_name:
            return f'{self.first_name} {self.last_name}'
        return self.first_name or str(self.id)

    @property
    def mention(self) -> str:
        """Return a text mention for the user.

        Prefers ``@username`` and falls back to the full name.
        """
        if self.username:
            return f'@{self.username}'
        return self.full_name

    async def get_chat_member(
        self,
        chat_id: ChatIdOrUsername,
    ) -> VarnaChatMember:
        """Return this user's :class:`VarnaChatMember` for ``chat_id``.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target supergroup or channel in the format ``@username``.

        Returns:
            The user's chat member object.

        Raises:
            RuntimeError: If this user has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot get chat member: this VarnaUser has no client attached'
            )

        from .chat_member import VarnaChatMember

        result = await self.client.get_chat_member(chat_id, self.id)
        return VarnaChatMember(result)

    async def is_creator(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user owns ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_creator

    async def is_admin(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user is an administrator of ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_administrator

    async def is_administrator(self, chat_id: ChatIdOrUsername) -> bool:
        """Alias for :meth:`is_admin`."""
        return await self.is_admin(chat_id)

    async def is_member(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user is a regular member of ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_regular_member

    async def is_restricted(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user is restricted in ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_restricted

    async def is_left(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user left ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_left

    async def is_banned(self, chat_id: ChatIdOrUsername) -> bool:
        """Return ``True`` if the user is banned (``kicked``) in ``chat_id``."""
        member = await self.get_chat_member(chat_id)
        return member.is_kicked

    def __str__(self) -> str:
        return self.full_name
