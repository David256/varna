"""Telegram message model.

See: https://core.telegram.org/bots/api#message
"""

from __future__ import annotations

from typing import Any, Optional

from varna.client import VarnaClient
from varna.command import VarnaCommand

from .base import VarnaObject
from .chat import VarnaChat
from .chat_action import VarnaChatAction
from .keyboard import InlineKeyboardMarkup
from .user import VarnaUser


class VarnaMessage(VarnaObject):
    """Represents a Telegram message."""

    _CAPTION_MEDIA_TYPES = frozenset({
        'animation',
        'audio',
        'document',
        'photo',
        'video',
        'video_note',
        'voice',
    })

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

        # Helper bound to this chat that can broadcast chat actions.
        self.action: VarnaChatAction = VarnaChatAction(
            self.chat.id,
            self.client,
        )

    @property
    def supports_caption(self) -> bool:
        """True if this message is a media type that can carry a caption."""
        return any(key in self.raw for key in self._CAPTION_MEDIA_TYPES)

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
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> VarnaMessage:
        """Send a text message to this message's chat.

        Args:
            text: The message text.
            reply_to_message_id: If set, the message is sent as a reply to
                that message id.
            reply_markup: Optional inline keyboard to attach to the message.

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
        if reply_markup is not None:
            kwargs['reply_markup'] = reply_markup

        result = await self.client.send_message(
            chat_id=self.chat.id,
            text=text,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply(
        self,
        text: str,
        *,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> VarnaMessage:
        """Reply to this message in its chat."""
        return await self.send_text(
            text,
            reply_to_message_id=self.message_id,
            reply_markup=reply_markup,
        )

    async def delete(self) -> bool:
        """Delete this message.

        Returns:
            ``True`` if the message was deleted.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot delete: this VarnaMessage has no client attached'
            )

        return await self.client.delete_message(
            chat_id=self.chat.id,
            message_id=self.message_id,
        )

    async def edit_text(self, text: str, **kwargs: Any) -> VarnaMessage:
        """Edit the text of this message.

        Args:
            text: The new text.
            **kwargs: Extra parameters for ``editMessageText``.

        Returns:
            The edited message as a :class:`VarnaMessage`.

        Raises:
            TypeError: If this message has no text.
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no client attached'
            )
        if self.text is None:
            raise TypeError('cannot edit text: this message has no text')

        result = await self.client.edit_message_text(
            chat_id=self.chat.id,
            message_id=self.message_id,
            text=text,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def edit_reply_markup(
        self,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> VarnaMessage:
        """Edit only this message's reply markup.

        Passing ``None`` (or omitting the argument) removes the current
        inline keyboard.

        Args:
            reply_markup: Optional inline keyboard.

        Returns:
            The edited message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit reply markup: this VarnaMessage has no client attached'
            )

        result = await self.client.edit_message_reply_markup(
            chat_id=self.chat.id,
            message_id=self.message_id,
            reply_markup=reply_markup,
        )
        return VarnaMessage(result, client=self.client)

    async def edit_caption(self, caption: str, **kwargs: Any) -> VarnaMessage:
        """Edit the caption of this media message.

        Args:
            caption: The new caption.
            **kwargs: Extra parameters for ``editMessageCaption``.

        Returns:
            The edited message as a :class:`VarnaMessage`.

        Raises:
            TypeError: If this message does not support captions.
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no client attached'
            )
        if not self.supports_caption:
            raise TypeError(
                'cannot edit caption: this message does not support captions'
            )

        result = await self.client.edit_message_caption(
            chat_id=self.chat.id,
            message_id=self.message_id,
            caption=caption,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)
