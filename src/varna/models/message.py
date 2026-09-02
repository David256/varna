"""Telegram message model.

See: https://core.telegram.org/bots/api#message
"""

from __future__ import annotations

from typing import Any, Optional, Union

from varna.client import VarnaClient
from varna.command import VarnaCommand
from varna.input_file import InputFile

from .animation import VarnaAnimation
from .audio import VarnaAudio
from .base import VarnaObject
from .chat import VarnaChat
from .chat_action import VarnaChatAction
from .document import VarnaDocument
from .keyboard import InlineKeyboardMarkup
from .message_entity import VarnaMessageEntities
from .photo import VarnaPhotoSize
from .user import VarnaUser
from .video import VarnaVideo
from .voice import VarnaVoice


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
            VarnaUser(data['from'], client=client) if 'from' in data else None
        )

        # Optional fields.
        self.text: Optional[str] = data.get('text')
        self.entities: list[dict[str, Any]] = data.get('entities', [])
        self.caption: Optional[str] = data.get('caption')
        self.caption_entities: list[dict[str, Any]] = data.get(
            'caption_entities', []
        )
        self.media_group_id: Optional[str] = data.get('media_group_id')

        # Ephemeral message fields.
        self.receiver_user: Optional[VarnaUser] = (
            VarnaUser(data['receiver_user'], client=client)
            if 'receiver_user' in data
            else None
        )
        self.ephemeral_message_id: Optional[int] = data.get(
            'ephemeral_message_id'
        )
        self.is_from_offline: bool = data.get('is_from_offline', False)

        # Object used to send messages back. It must provide an async
        # ``send_message(chat_id, text, reply_to_message_id=None)`` method.
        self.client: Optional[VarnaClient] = client

        # Processed view of ``entities``.
        self.message_entities: VarnaMessageEntities = VarnaMessageEntities(
            self.entities,
            text=self.text,
        )

        # A command is only built when the text looks like one.
        self.command: Optional[VarnaCommand] = VarnaCommand.from_text(self.text)

        # Photo messages carry an array of PhotoSize objects (smallest to
        # largest). Each PhotoSize keeps a reference to the client so it can
        # be downloaded.
        self.photo: Optional[list[VarnaPhotoSize]] = self._build_photo()

        # Document messages carry a single VarnaDocument.
        self.document: Optional[VarnaDocument] = self._build_document()

        # Audio messages carry a single VarnaAudio.
        self.audio: Optional[VarnaAudio] = self._build_audio()

        # Video messages carry a single VarnaVideo.
        self.video: Optional[VarnaVideo] = self._build_video()

        # Voice messages carry a single VarnaVoice.
        self.voice: Optional[VarnaVoice] = self._build_voice()

        # Animation messages carry a single VarnaAnimation.
        self.animation: Optional[VarnaAnimation] = self._build_animation()

        # Helper bound to this chat that can broadcast chat actions.
        self.action: VarnaChatAction = VarnaChatAction(
            self.chat.id,
            self.client,
        )

    def _build_photo(self) -> Optional[list[VarnaPhotoSize]]:
        """Build PhotoSize objects from the raw ``photo`` array."""
        payload = self._raw.get('photo')
        if payload is None:
            return None
        return [VarnaPhotoSize(item, client=self.client) for item in payload]

    def _build_document(self) -> Optional[VarnaDocument]:
        """Build a VarnaDocument from the raw ``document`` field."""
        payload = self._raw.get('document')
        if not payload:
            return None
        return VarnaDocument(payload, client=self.client)

    def _build_audio(self) -> Optional[VarnaAudio]:
        """Build a VarnaAudio from the raw ``audio`` field."""
        payload = self._raw.get('audio')
        if not payload:
            return None
        return VarnaAudio(payload, client=self.client)

    def _build_video(self) -> Optional[VarnaVideo]:
        """Build a VarnaVideo from the raw ``video`` field."""
        payload = self._raw.get('video')
        if not payload:
            return None
        return VarnaVideo(payload, client=self.client)

    def _build_voice(self) -> Optional[VarnaVoice]:
        """Build a VarnaVoice from the raw ``voice`` field."""
        payload = self._raw.get('voice')
        if not payload:
            return None
        return VarnaVoice(payload, client=self.client)

    def _build_animation(self) -> Optional[VarnaAnimation]:
        """Build a VarnaAnimation from the raw ``animation`` field."""
        payload = self._raw.get('animation')
        if not payload:
            return None
        return VarnaAnimation(payload, client=self.client)

    @property
    def is_photo(self) -> bool:
        """True if this message contains a photo."""
        return bool(self.photo)

    @property
    def is_document(self) -> bool:
        """True if this message contains a document."""
        return self.document is not None

    @property
    def is_audio(self) -> bool:
        """True if this message contains an audio file."""
        return self.audio is not None

    @property
    def is_video(self) -> bool:
        """True if this message contains a video."""
        return self.video is not None

    @property
    def is_voice(self) -> bool:
        """True if this message contains a voice note."""
        return self.voice is not None

    @property
    def is_animation(self) -> bool:
        """True if this message contains an animation."""
        return self.animation is not None

    @property
    def is_ephemeral(self) -> bool:
        """True if this message is an ephemeral message."""
        return self.ephemeral_message_id is not None

    @property
    def largest_photo(self) -> Optional[VarnaPhotoSize]:
        """Return the largest available photo size."""
        if not self.photo:
            return None
        return max(self.photo, key=lambda size: size.area)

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
        return self.message_entities.urls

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

    async def send_photo(
        self,
        photo: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a photo to this message's chat.

        Args:
            photo: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_photo`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send a photo: this VarnaMessage has no client attached'
            )

        result = await self.client.send_photo(
            chat_id=self.chat.id,
            photo=photo,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_photo(
        self,
        photo: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with a photo to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_photo(photo, **kwargs)

    async def download_photo(self) -> bytes:
        """Download the largest available photo size as ``bytes``.

        Raises:
            TypeError: If this message does not contain a photo.
        """
        photo = self.largest_photo
        if photo is None:
            raise TypeError('cannot download photo: this message has no photo')

        return await photo.download()

    async def send_document(
        self,
        document: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a document to this message's chat.

        Args:
            document: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_document`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send a document: this VarnaMessage has no client attached'
            )

        result = await self.client.send_document(
            chat_id=self.chat.id,
            document=document,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_document(
        self,
        document: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with a document to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_document(document, **kwargs)

    async def download_document(self) -> bytes:
        """Download this message's document as ``bytes``.

        Raises:
            TypeError: If this message does not contain a document.
        """
        if self.document is None:
            raise TypeError(
                'cannot download document: this message has no document'
            )

        return await self.document.download()

    async def send_audio(
        self,
        audio: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send an audio file to this message's chat.

        Args:
            audio: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_audio`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send audio: this VarnaMessage has no client attached'
            )

        result = await self.client.send_audio(
            chat_id=self.chat.id,
            audio=audio,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_audio(
        self,
        audio: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with an audio file to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_audio(audio, **kwargs)

    async def download_audio(self) -> bytes:
        """Download this message's audio file as ``bytes``.

        Raises:
            TypeError: If this message does not contain audio.
        """
        if self.audio is None:
            raise TypeError('cannot download audio: this message has no audio')

        return await self.audio.download()

    async def send_video(
        self,
        video: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a video to this message's chat.

        Args:
            video: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_video`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send a video: this VarnaMessage has no client attached'
            )

        result = await self.client.send_video(
            chat_id=self.chat.id,
            video=video,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_video(
        self,
        video: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with a video to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_video(video, **kwargs)

    async def download_video(self) -> bytes:
        """Download this message's video file as ``bytes``.

        Raises:
            TypeError: If this message does not contain a video.
        """
        if self.video is None:
            raise TypeError('cannot download video: this message has no video')

        return await self.video.download()

    async def send_voice(
        self,
        voice: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a voice note to this message's chat.

        Args:
            voice: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_voice`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send a voice note: this VarnaMessage has no client attached'
            )

        result = await self.client.send_voice(
            chat_id=self.chat.id,
            voice=voice,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_voice(
        self,
        voice: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with a voice note to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_voice(voice, **kwargs)

    async def download_voice(self) -> bytes:
        """Download this message's voice note as ``bytes``.

        Raises:
            TypeError: If this message does not contain a voice note.
        """
        if self.voice is None:
            raise TypeError('cannot download voice: this message has no voice')

        return await self.voice.download()

    async def send_animation(
        self,
        animation: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send an animation (GIF) to this message's chat.

        Args:
            animation: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaClient.send_animation`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot send an animation: this VarnaMessage has no client attached'
            )

        result = await self.client.send_animation(
            chat_id=self.chat.id,
            animation=animation,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)

    async def reply_animation(
        self,
        animation: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with an animation (GIF) to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_animation(animation, **kwargs)

    async def download_animation(self) -> bytes:
        """Download this message's animation as ``bytes``.

        Raises:
            TypeError: If this message does not contain an animation.
        """
        if self.animation is None:
            raise TypeError(
                'cannot download animation: this message has no animation'
            )

        return await self.animation.download()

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

    # ------------------------------------------------------------------ #
    # Ephemeral message helpers                                            #
    # ------------------------------------------------------------------ #

    def _ephemeral_receiver_user_id(self, action: str) -> int:
        """Return the receiver user id required for an ephemeral action.

        Raises:
            TypeError: If this message is not an ephemeral message sent by
                the bot (it has no ``ephemeral_message_id`` or no
                ``receiver_user``).
        """
        if self.ephemeral_message_id is None or self.receiver_user is None:
            raise TypeError(
                f'cannot {action}: this message is not an ephemeral message '
                'sent by the bot'
            )
        return self.receiver_user.id

    async def edit_ephemeral_text(
        self,
        text: str,
        **kwargs: Any,
    ) -> bool:
        """Edit the text of this ephemeral message.

        Args:
            text: The new text.
            **kwargs: Extra parameters for ``editEphemeralMessageText``.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no client attached'
            )

        if self.ephemeral_message_id is None:
            raise ValueError(
                'cannot edit: ephemeral message id is None'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.client.edit_ephemeral_message_text(
            chat_id=self.chat.id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=self.ephemeral_message_id,
            text=text,
            **kwargs,
        )

    async def edit_ephemeral_media(
        self,
        media: Any,
        **kwargs: Any,
    ) -> bool:
        """Edit the media of this ephemeral message.

        Args:
            media: The new ``InputMedia`` payload (a dictionary or any object
                with a ``to_dict`` method).
            **kwargs: Extra parameters for ``editEphemeralMessageMedia``.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no client attached'
            )

        if self.ephemeral_message_id is None:
            raise ValueError(
                'cannot edit media: ephemeral message id is None'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.client.edit_ephemeral_message_media(
            chat_id=self.chat.id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=self.ephemeral_message_id,
            media=media,
            **kwargs,
        )

    async def edit_ephemeral_caption(
        self,
        caption: str,
        **kwargs: Any,
    ) -> bool:
        """Edit the caption of this ephemeral message.

        Args:
            caption: The new caption.
            **kwargs: Extra parameters for ``editEphemeralMessageCaption``.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no client attached'
            )

        if self.ephemeral_message_id is None:
            raise ValueError(
                'cannot edit caption: ephemeral message id is None'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.client.edit_ephemeral_message_caption(
            chat_id=self.chat.id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=self.ephemeral_message_id,
            caption=caption,
            **kwargs,
        )

    async def edit_ephemeral_reply_markup(
        self,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> bool:
        """Edit only this ephemeral message's reply markup.

        Passing ``None`` (or omitting the argument) removes the current
        inline keyboard.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot edit reply markup: this VarnaMessage has no client attached'
            )

        if self.ephemeral_message_id is None:
            raise ValueError(
                'cannot edit reply markup: ephemeral message id is None'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.client.edit_ephemeral_message_reply_markup(
            chat_id=self.chat.id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=self.ephemeral_message_id,
            reply_markup=reply_markup,
        )

    async def delete_ephemeral(self) -> bool:
        """Delete this ephemeral message.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot delete: this VarnaMessage has no client attached'
            )

        if self.ephemeral_message_id is None:
            raise ValueError(
                'cannot delete: ephemeral message id is None'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('delete')
        return await self.client.delete_ephemeral_message(
            chat_id=self.chat.id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=self.ephemeral_message_id,
        )

    async def reply_ephemeral(
        self,
        text: str,
        *,
        reply_markup: Optional[InlineKeyboardMarkup] = None,
    ) -> VarnaMessage:
        """Reply to this ephemeral message with another ephemeral message.

        The reply is sent to the user who sent this message and remains
        invisible to the other chat members.

        Args:
            text: The reply text.
            reply_markup: Optional inline keyboard to attach to the message.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no client attached.
            TypeError: If this message is not an incoming ephemeral message.
        """
        if self.client is None:
            raise RuntimeError(
                'cannot reply: this VarnaMessage has no client attached'
            )
        if self.ephemeral_message_id is None or self.from_user is None:
            raise TypeError(
                'cannot reply: this message is not an incoming ephemeral message'
            )

        kwargs: dict[str, Any] = {
            'receiver_user_id': self.from_user.id,
            'reply_parameters': {
                'ephemeral_message_id': self.ephemeral_message_id,
            },
        }
        if reply_markup is not None:
            kwargs['reply_markup'] = reply_markup

        result = await self.client.send_message(
            chat_id=self.chat.id,
            text=text,
            **kwargs,
        )
        return VarnaMessage(result, client=self.client)
