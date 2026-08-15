"""Telegram message model.

See: https://core.telegram.org/bots/api#message
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient
from varna.command import VarnaCommand

from .base import VarnaObject
from .chat import VarnaChat
from .user import VarnaUser


class VarnaMessage(VarnaObject):
    """Represents a Telegram message."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.message_id: int = data['message_id']
        self.date: int = data['date']
        self.chat: VarnaChat = VarnaChat(data['chat'])

        # The sender is optional (channel posts and messages sent on behalf
        # of a chat do not include it). The JSON key is the reserved word
        # ``from``, hence the ``from_user`` attribute name.
        self.from_user: Optional[VarnaUser] = (
            VarnaUser(data['from']) if 'from' in data else None
        )

        # Optional fields.
        self.text: Optional[str] = data.get('text')
        self.entities: list[dict[str, Any]] = data.get('entities', [])

        # A command is only built when the text looks like one.
        self.command: Optional[VarnaCommand] = VarnaCommand.from_text(self.text)

        # Object used to send messages back. It must provide an async
        # ``send_message(chat_id, text, reply_to_message_id=None)`` method.
        self.client: Optional[VarnaClient] = client

    @property
    def urls(self) -> list[str]:
        """Return every URL found in the message entities.

        Handles both ``url`` entities (the URL is part of the text) and
        ``text_link`` entities (the URL is stored in the entity).
        """
        urls: list[str] = []
        if not self.text:
            return urls

        for entity in self.entities:
            entity_type = entity.get('type')
            if entity_type == 'url':
                offset = entity.get('offset', 0)
                length = entity.get('length', 0)
                url = self.text[offset:offset + length]
                if url:
                    urls.append(url)
            elif entity_type == 'text_link':
                url = entity.get('url')
                if url:
                    urls.append(url)

        return urls

    async def send_text(
        self,
        text: str,
        *,
        reply_to_message_id: Optional[int] = None,
    ) -> VarnaMessage:
        """Send a text message to this message's chat.

        Args:
            text: The message text.
            reply_to_message_id: If set, the message is sent as a reply to
                that message id.

        Returns:
            The sent message as a :class:`VarnaMessage`.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send a message: this VarnaMessage has no client attached'
            )

        kwargs: dict[str, Any] = {}
        if reply_to_message_id is not None:
            kwargs['reply_to_message_id'] = reply_to_message_id

        result = await self.client.send_message(
            chat_id=self.chat.id,
            text=text,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply(self, text: str) -> VarnaMessage:
        """Reply to this message in its chat."""
        return await self.send_text(
            text,
            reply_to_message_id=self.message_id,
        )
