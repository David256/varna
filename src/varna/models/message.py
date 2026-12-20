"""Telegram message model.

See: https://core.telegram.org/bots/api#message
"""

from __future__ import annotations

from typing import Any, Optional, Union

from varna._protocols import BotLike
from varna.command import VarnaCommand
from varna.input_file import InputFile, PhotoInput

from .animation import VarnaAnimation
from .audio import VarnaAudio
from .base import VarnaObject
from .chat import VarnaChat
from .chat_action import VarnaChatAction
from .document import VarnaDocument
from .input_media import InputMedia
from .keyboard import (
    ForceReply,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from .message_entity import VarnaMessageEntities
from .photo import VarnaPhotoSize
from .reaction import VarnaReactionType
from .sticker import VarnaSticker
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
        bot: Optional[BotLike] = None,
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
            VarnaUser(data['from'], bot=bot) if 'from' in data else None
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
            VarnaUser(data['receiver_user'], bot=bot)
            if 'receiver_user' in data
            else None
        )
        self.ephemeral_message_id: Optional[int] = data.get(
            'ephemeral_message_id'
        )
        self.is_from_offline: bool = data.get('is_from_offline', False)

        # Object used to send messages back. It must provide the high-level
        # methods defined by ``BotLike`` (send_message, edit_message_text,
        # delete_message, ...).
        self.bot: Optional[BotLike] = bot

        # Processed view of ``entities``.
        self.message_entities: VarnaMessageEntities = VarnaMessageEntities(
            self.entities,
            text=self.text,
        )

        # A command is only built when the text looks like one.
        self.command: Optional[VarnaCommand] = VarnaCommand.from_text(self.text)

        # Photo messages carry an array of PhotoSize objects (smallest to
        # largest). Each PhotoSize keeps a reference to the bot so it can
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

        # Sticker messages carry a single VarnaSticker.
        self.sticker: Optional[VarnaSticker] = self._build_sticker()

        # A message can be a reply to another message. The replied-to
        # message is exposed as a fully-formed VarnaMessage.
        self.replied_message: Optional[VarnaMessage] = (
            self._build_replied_message()
        )

        # Helper bound to this chat that can broadcast chat actions.
        self.action: VarnaChatAction = VarnaChatAction(
            self.chat.id,
            self.bot,
        )

    def _build_photo(self) -> Optional[list[VarnaPhotoSize]]:
        """Build PhotoSize objects from the raw ``photo`` array."""
        payload = self._raw.get('photo')
        if payload is None:
            return None
        return [VarnaPhotoSize(item, bot=self.bot) for item in payload]

    def _build_document(self) -> Optional[VarnaDocument]:
        """Build a VarnaDocument from the raw ``document`` field."""
        payload = self._raw.get('document')
        if not payload:
            return None
        return VarnaDocument(payload, bot=self.bot)

    def _build_audio(self) -> Optional[VarnaAudio]:
        """Build a VarnaAudio from the raw ``audio`` field."""
        payload = self._raw.get('audio')
        if not payload:
            return None
        return VarnaAudio(payload, bot=self.bot)

    def _build_video(self) -> Optional[VarnaVideo]:
        """Build a VarnaVideo from the raw ``video`` field."""
        payload = self._raw.get('video')
        if not payload:
            return None
        return VarnaVideo(payload, bot=self.bot)

    def _build_voice(self) -> Optional[VarnaVoice]:
        """Build a VarnaVoice from the raw ``voice`` field."""
        payload = self._raw.get('voice')
        if not payload:
            return None
        return VarnaVoice(payload, bot=self.bot)

    def _build_animation(self) -> Optional[VarnaAnimation]:
        """Build a VarnaAnimation from the raw ``animation`` field."""
        payload = self._raw.get('animation')
        if not payload:
            return None
        return VarnaAnimation(payload, bot=self.bot)

    def _build_sticker(self) -> Optional[VarnaSticker]:
        """Build a VarnaSticker from the raw ``sticker`` field."""
        payload = self._raw.get('sticker')
        if not payload:
            return None
        return VarnaSticker(payload, bot=self.bot)

    def _build_replied_message(self) -> Optional[VarnaMessage]:
        """Build a VarnaMessage from the raw ``reply_to_message`` field."""
        payload = self._raw.get('reply_to_message')
        if payload is None:
            return None
        return VarnaMessage(payload, bot=self.bot)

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
    def is_sticker(self) -> bool:
        """True if this message contains a sticker."""
        return self.sticker is not None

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
        reply_markup: Optional[
            Union[
                InlineKeyboardMarkup,
                ReplyKeyboardMarkup,
                ReplyKeyboardRemove,
                ForceReply,
                dict[str, Any],
            ]
        ] = None,
    ) -> VarnaMessage:
        """Send a text message to this message's chat.

        Args:
            text: The message text.
            reply_to_message_id: If set, the message is sent as a reply to
                that message id.
            reply_markup: Optional keyboard to attach to the message.

        Returns:
            The sent message as a :class:`VarnaMessage`.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a message: this VarnaMessage has no bot attached'
            )

        kwargs: dict[str, Any] = {}
        if reply_to_message_id is not None:
            kwargs['reply_to_message_id'] = reply_to_message_id
        if reply_markup is not None:
            kwargs['reply_markup'] = reply_markup

        return await self.bot.send_message(self.chat, text, **kwargs)

    async def send_message(
        self,
        text: str,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Alias for :meth:`send_text`."""
        return await self.send_text(text, **kwargs)

    async def reply(
        self,
        text: str,
        *,
        reply_markup: Optional[
            Union[
                InlineKeyboardMarkup,
                ReplyKeyboardMarkup,
                ReplyKeyboardRemove,
                ForceReply,
                dict[str, Any],
            ]
        ] = None,
    ) -> VarnaMessage:
        """Reply to this message in its chat."""
        return await self.send_text(
            text,
            reply_to_message_id=self.message_id,
            reply_markup=reply_markup,
        )

    async def send_photo(
        self,
        photo: PhotoInput,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a photo to this message's chat.

        Args:
            photo: A ``file_id``, an HTTP URL, an :class:`InputFile`,
                raw ``bytes``/``bytearray``, or a Pillow image.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaBot.send_photo`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a photo: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_photo(self.chat, photo, **kwargs)

    async def reply_photo(
        self,
        photo: PhotoInput,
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
                :meth:`VarnaBot.send_document`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a document: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_document(self.chat, document, **kwargs)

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
                :meth:`VarnaBot.send_audio`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send audio: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_audio(self.chat, audio, **kwargs)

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
                :meth:`VarnaBot.send_video`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a video: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_video(self.chat, video, **kwargs)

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
                :meth:`VarnaBot.send_voice`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a voice note: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_voice(self.chat, voice, **kwargs)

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
                :meth:`VarnaBot.send_animation`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send an animation: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_animation(self.chat, animation, **kwargs)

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

    async def send_sticker(
        self,
        sticker: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a sticker to this message's chat.

        Args:
            sticker: A ``file_id``, an HTTP URL, or an :class:`InputFile`.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaBot.send_sticker`.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a sticker: this VarnaMessage has no bot attached'
            )

        return await self.bot.send_sticker(self.chat, sticker, **kwargs)

    async def reply_sticker(
        self,
        sticker: Union[str, InputFile],
        **kwargs: Any,
    ) -> VarnaMessage:
        """Reply with a sticker to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_sticker(sticker, **kwargs)

    async def download_sticker(self) -> bytes:
        """Download this message's sticker as ``bytes``.

        Raises:
            TypeError: If this message does not contain a sticker.
        """
        if self.sticker is None:
            raise TypeError(
                'cannot download sticker: this message has no sticker'
            )

        return await self.sticker.download()

    async def send_media_group(
        self,
        media: list[Union[InputMedia, dict[str, Any]]],
        **kwargs: Any,
    ) -> list[VarnaMessage]:
        """Send an album to this message's chat.

        Args:
            media: A list of 2-10 :class:`InputMedia` objects (or raw
                payload dictionaries) describing the messages to send.
            **kwargs: Extra parameters forwarded to
                :meth:`VarnaBot.send_media_group`.

        Returns:
            The sent messages as a list of :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot send a media group: this VarnaMessage has no bot '
                'attached'
            )

        return await self.bot.send_media_group(self.chat, media, **kwargs)

    async def reply_media_group(
        self,
        media: list[Union[InputMedia, dict[str, Any]]],
        **kwargs: Any,
    ) -> list[VarnaMessage]:
        """Reply with an album to this message in its chat."""
        kwargs.setdefault('reply_parameters', {'message_id': self.message_id})
        return await self.send_media_group(media, **kwargs)

    async def delete(self) -> bool:
        """Delete this message.

        Returns:
            ``True`` if the message was deleted.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot delete: this VarnaMessage has no bot attached'
            )

        return await self.bot.delete_message(self.chat, self.message_id)

    async def set_reaction(
        self,
        reaction: Optional[list[Union[dict[str, Any], VarnaReactionType]]] = None,
        *,
        is_big: Optional[bool] = None,
    ) -> bool:
        """Change the chosen reactions on this message.

        Args:
            reaction: A list of reaction types, each of them either a raw
                payload dictionary or a :class:`VarnaReactionType` object
                (``emoji``, ``custom_emoji`` or ``paid``). Pass an empty
                list to remove all reactions from the message.
            is_big: Pass ``True`` to set the reaction with a big animation.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot set reaction: this VarnaMessage has no bot attached'
            )

        return await self.bot.set_message_reaction(
            self.chat,
            self.message_id,
            reaction,
            is_big=is_big,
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
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no bot attached'
            )
        if self.text is None:
            raise TypeError('cannot edit text: this message has no text')

        return await self.bot.edit_message_text(
            self.chat,
            self.message_id,
            text,
            **kwargs,
        )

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
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit reply markup: this VarnaMessage has no bot attached'
            )

        return await self.bot.edit_message_reply_markup(
            chat_id=self.chat,
            message_id=self.message_id,
            reply_markup=reply_markup,
        )

    async def edit_caption(self, caption: str, **kwargs: Any) -> VarnaMessage:
        """Edit the caption of this media message.

        Args:
            caption: The new caption.
            **kwargs: Extra parameters for ``editMessageCaption``.

        Returns:
            The edited message as a :class:`VarnaMessage`.

        Raises:
            TypeError: If this message does not support captions.
            RuntimeError: If this message has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no bot attached'
            )
        if not self.supports_caption:
            raise TypeError(
                'cannot edit caption: this message does not support captions'
            )

        return await self.bot.edit_message_caption(
            self.chat,
            self.message_id,
            caption,
            **kwargs,
        )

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
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no bot attached'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.bot.edit_ephemeral_message_text(
            self.chat,
            receiver_user_id,
            self.ephemeral_message_id,
            text,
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
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no bot attached'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.bot.edit_ephemeral_message_media(
            self.chat,
            receiver_user_id,
            self.ephemeral_message_id,
            media,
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
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit: this VarnaMessage has no bot attached'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.bot.edit_ephemeral_message_caption(
            self.chat,
            receiver_user_id,
            self.ephemeral_message_id,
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
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot edit reply markup: this VarnaMessage has no bot attached'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('edit')
        return await self.bot.edit_ephemeral_message_reply_markup(
            self.chat,
            receiver_user_id,
            self.ephemeral_message_id,
            reply_markup=reply_markup,
        )

    async def delete_ephemeral(self) -> bool:
        """Delete this ephemeral message.

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an ephemeral message sent by
                the bot.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot delete: this VarnaMessage has no bot attached'
            )

        receiver_user_id = self._ephemeral_receiver_user_id('delete')
        return await self.bot.delete_ephemeral_message(
            self.chat,
            receiver_user_id,
            self.ephemeral_message_id,
        )

    async def reply_ephemeral(
        self,
        text: str,
        *,
        reply_markup: Optional[
            Union[
                InlineKeyboardMarkup,
                ReplyKeyboardMarkup,
                ReplyKeyboardRemove,
                ForceReply,
                dict[str, Any],
            ]
        ] = None,
    ) -> VarnaMessage:
        """Reply to this ephemeral message with another ephemeral message.

        The reply is sent to the user who sent this message and remains
        invisible to the other chat members.

        Args:
            text: The reply text.
            reply_markup: Optional keyboard to attach to the message.

        Returns:
            The sent message as a :class:`VarnaMessage`.

        Raises:
            RuntimeError: If this message has no bot attached.
            TypeError: If this message is not an incoming ephemeral message.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot reply: this VarnaMessage has no bot attached'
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

        return await self.bot.send_message(self.chat, text, **kwargs)
