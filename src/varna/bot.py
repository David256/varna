"""VarnaBot: ties together the client and the event listeners.

``VarnaBot`` is the high-level facade of the library. It accepts and returns
``Varna*`` model objects wherever possible and delegates the actual network
I/O to a low-level :class:`VarnaClient` (available as :attr:`VarnaBot.client`
for advanced use).
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

from varna._protocols import Chat, ChatIdOrUsername, User
from varna.client import (
    DEFAULT_REQUEST_TIMEOUT,
    MessageEntityDict,
    ReactionType,
    TelegramError,
    VarnaClient,
)
from varna.event import (
    CallbackQueryHandlerType,
    ChatJoinRequestHandlerType,
    ChosenInlineResultHandlerType,
    EventListener,
    EventType,
    InlineQueryHandlerType,
    MessageHandlerType,
)
from varna.input_file import InputFile, PhotoInput
from varna.log import logger
from varna.models import (
    InlineKeyboardMarkup,
    InlineQueryResult,
    InlineQueryResultsButton,
    InputMedia,
    InputProfilePhoto,
    VarnaBotCommand,
    VarnaBotCommandScope,
    VarnaBotDescription,
    VarnaBotFullInfo,
    VarnaBotName,
    VarnaBotShortDescription,
    VarnaCallbackQuery,
    VarnaChat,
    VarnaChatFullInfo,
    VarnaChatInviteLink,
    VarnaChatJoinRequest,
    VarnaChatMember,
    VarnaChosenInlineResult,
    VarnaFile,
    VarnaInlineQuery,
    VarnaInputSticker,
    VarnaMaskPosition,
    VarnaMessage,
    VarnaSticker,
    VarnaStickerSet,
    VarnaUpdate,
    VarnaUser,
)


class VarnaBot:
    """Poll updates from Telegram and dispatch them to registered listeners."""

    def __init__(
        self,
        token: str | None = None,
        *,
        client: VarnaClient | None = None,
        base_url: str | None = None,
        listeners: list[type[Any]] | None = None,
    ) -> None:
        """Create a bot.

        Args:
            token: Bot token. Required unless ``client`` is provided.
            client: An existing :class:`VarnaClient` to reuse.
            base_url: API base URL used when creating a client from ``token``.
            listeners: Listener classes to register upfront.

        Raises:
            ValueError: If neither ``token`` nor ``client`` is provided.
        """
        self.event_listener = EventListener(self)

        self.client: VarnaClient
        if client is not None:
            self.client = client
        elif token:
            self.client = (
                VarnaClient(token, base_url=base_url)
                if base_url is not None
                else VarnaClient(token)
            )
        else:
            raise ValueError('a token or a client is required')

        self.listener_classes: list[type[Any]] = []
        for listener in listeners or []:
            self.add_listener(listener)

    # ------------------------------------------------------------------ #
    # Conversion helpers                                                   #
    # ------------------------------------------------------------------ #

    def _chat_id(self, chat: Chat) -> ChatIdOrUsername:
        """Resolve a ``VarnaChat`` or raw chat id into a raw chat id."""
        return chat.id if isinstance(chat, VarnaChat) else chat

    def _user_id(self, user: User) -> int:
        """Resolve a ``VarnaUser`` or raw user id into a raw user id."""
        return user.id if isinstance(user, VarnaUser) else user

    def _message(self, data: dict[str, Any]) -> VarnaMessage:
        """Wrap a raw message payload into a :class:`VarnaMessage`."""
        return VarnaMessage(data, bot=self)

    def _sticker(self, data: dict[str, Any]) -> VarnaSticker:
        """Wrap a raw sticker payload into a :class:`VarnaSticker`."""
        return VarnaSticker(data, bot=self)

    def _sticker_set(self, data: dict[str, Any]) -> VarnaStickerSet:
        """Wrap a raw sticker set payload into a :class:`VarnaStickerSet`."""
        return VarnaStickerSet(data, bot=self)

    def _chat_member(self, data: dict[str, Any]) -> VarnaChatMember:
        """Wrap a raw chat member payload into a :class:`VarnaChatMember`."""
        return VarnaChatMember(data, bot=self)

    def _chat_invite_link(
        self,
        data: dict[str, Any],
    ) -> VarnaChatInviteLink:
        """Wrap a raw invite link payload into a :class:`VarnaChatInviteLink`."""
        return VarnaChatInviteLink(data, bot=self)

    # ------------------------------------------------------------------ #
    # Listener registration                                               #
    # ------------------------------------------------------------------ #

    def add_listener(self, cls: type[Any]) -> None:
        """Register a listener class.

        The class is instantiated with the bot itself and every method
        decorated with :class:`EventHandler` is collected.
        """
        self.listener_classes.append(cls)
        self.event_listener.register_listener(cls)

    # ------------------------------------------------------------------ #
    # Dispatch                                                            #
    # ------------------------------------------------------------------ #

    def _event_types_for(self, message: VarnaMessage) -> list[EventType]:
        """Return the event types that match a message's content."""
        raw = message.raw

        # Every message matches the generic MESSAGE event type.
        event_types: list[EventType] = [EventType.MESSAGE]

        media_types = (
            ('photo', EventType.PHOTO),
            ('document', EventType.DOCUMENT),
            ('video', EventType.VIDEO),
            ('video_note', EventType.VIDEO_NOTE),
            ('animation', EventType.ANIMATION),
            ('audio', EventType.AUDIO),
            ('voice', EventType.VOICE),
            ('sticker', EventType.STICKER),
            ('dice', EventType.DICE),
            ('new_chat_members', EventType.NEW_CHAT_MEMBERS),
        )
        for key, event_type in media_types:
            if key in raw:
                event_types.append(event_type)
                return event_types

        if message.command is not None:
            event_types.append(EventType.COMMAND)
            return event_types

        if message.text is not None:
            if message.text.startswith('#'):
                event_types.append(EventType.HASHTAG)
            else:
                event_types.append(EventType.TEXT)
            return event_types

        return event_types

    async def process_message(self, message: VarnaMessage) -> None:
        """Dispatch a single message to every matching listener."""
        for event_type in self._event_types_for(message):
            for handler in self.event_listener.listeners.get(
                event_type, {}
            ).values():
                await cast(MessageHandlerType, handler)(message)

    async def process_callback_query(
        self,
        callback_query: VarnaCallbackQuery,
    ) -> None:
        """Dispatch a callback query to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.CALLBACK_QUERY, {}
        ).values():
            await cast(CallbackQueryHandlerType, handler)(callback_query)

    async def process_inline_query(
        self,
        inline_query: VarnaInlineQuery,
    ) -> None:
        """Dispatch an inline query to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.INLINE_QUERY, {}
        ).values():
            await cast(InlineQueryHandlerType, handler)(inline_query)

    async def process_chosen_inline_result(
        self,
        chosen_inline_result: VarnaChosenInlineResult,
    ) -> None:
        """Dispatch a chosen inline result to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.CHOSEN_INLINE_RESULT, {}
        ).values():
            await cast(ChosenInlineResultHandlerType, handler)(
                chosen_inline_result
            )

    async def process_chat_join_request(
        self,
        chat_join_request: VarnaChatJoinRequest,
    ) -> None:
        """Dispatch a chat join request to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.CHAT_JOIN_REQUEST, {}
        ).values():
            await cast(ChatJoinRequestHandlerType, handler)(chat_join_request)

    async def process_update(self, raw_update: dict) -> None:
        """Build a :class:`VarnaUpdate` and dispatch its contents."""
        update = VarnaUpdate(raw_update, bot=self)
        for message in update.messages():
            await self.process_message(message)
        if update.callback_query is not None:
            await self.process_callback_query(update.callback_query)
        if update.inline_query is not None:
            await self.process_inline_query(update.inline_query)
        if update.chosen_inline_result is not None:
            await self.process_chosen_inline_result(
                update.chosen_inline_result
            )
        if update.chat_join_request is not None:
            await self.process_chat_join_request(update.chat_join_request)

    # ------------------------------------------------------------------ #
    # Sending messages                                                    #
    # ------------------------------------------------------------------ #

    async def send_message(
        self,
        chat: Chat,
        text: str,
        *,
        reply_to_message_id: int | None = None,
        receiver_user_id: User | None = None,
        callback_query_id: str | None = None,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a text message and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendmessage
        """
        result = await self.client.send_message(
            self._chat_id(chat),
            text,
            reply_to_message_id=reply_to_message_id,
            receiver_user_id=(
                self._user_id(receiver_user_id)
                if receiver_user_id is not None
                else None
            ),
            callback_query_id=callback_query_id,
            **kwargs,
        )
        return self._message(result)

    async def send_photo(
        self,
        chat: Chat,
        photo: PhotoInput,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a photo and return it as a :class:`VarnaMessage`.

        ``photo`` may be a ``file_id``, an HTTP URL, an :class:`InputFile`,
        raw ``bytes``/``bytearray``, or a Pillow image.

        See: https://core.telegram.org/bots/api#sendphoto
        """
        return self._message(
            await self.client.send_photo(self._chat_id(chat), photo, **kwargs)
        )

    async def send_document(
        self,
        chat: Chat,
        document: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a document and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#senddocument
        """
        return self._message(
            await self.client.send_document(
                self._chat_id(chat), document, **kwargs
            )
        )

    async def send_audio(
        self,
        chat: Chat,
        audio: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send an audio file and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendaudio
        """
        return self._message(
            await self.client.send_audio(self._chat_id(chat), audio, **kwargs)
        )

    async def send_video(
        self,
        chat: Chat,
        video: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a video and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendvideo
        """
        return self._message(
            await self.client.send_video(self._chat_id(chat), video, **kwargs)
        )

    async def send_animation(
        self,
        chat: Chat,
        animation: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send an animation (GIF) and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendanimation
        """
        return self._message(
            await self.client.send_animation(
                self._chat_id(chat), animation, **kwargs
            )
        )

    async def send_voice(
        self,
        chat: Chat,
        voice: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a voice note and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendvoice
        """
        return self._message(
            await self.client.send_voice(self._chat_id(chat), voice, **kwargs)
        )

    async def send_sticker(
        self,
        chat: Chat,
        sticker: str | InputFile,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Send a sticker and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#sendsticker
        """
        return self._message(
            await self.client.send_sticker(
                self._chat_id(chat), sticker, **kwargs
            )
        )

    async def send_media_group(
        self,
        chat: Chat,
        media: list[InputMedia | dict[str, Any]],
        **kwargs: Any,
    ) -> list[VarnaMessage]:
        """Send an album and return the messages as ``VarnaMessage`` objects.

        ``media`` is a list of 2-10 :class:`InputMedia` objects (or raw
        payload dictionaries) describing the messages to send.

        See: https://core.telegram.org/bots/api#sendmediagroup
        """
        result = await self.client.send_media_group(
            self._chat_id(chat), media, **kwargs
        )
        return [self._message(item) for item in result]

    # ------------------------------------------------------------------ #
    # Files                                                               #
    # ------------------------------------------------------------------ #

    async def get_file(self, file_id: str) -> VarnaFile:
        """Return basic information about a file as a :class:`VarnaFile`.

        See: https://core.telegram.org/bots/api#getfile
        """
        return VarnaFile(await self.client.get_file(file_id), bot=self)

    async def download_file(
        self,
        file_path: str,
        *,
        request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    ) -> bytes:
        """Download a file using the ``file_path`` returned by getFile.

        See: https://core.telegram.org/bots/api#getfile
        """
        return await self.client.download_file(
            file_path,
            request_timeout=request_timeout,
        )

    # ------------------------------------------------------------------ #
    # Sticker sets                                                        #
    # ------------------------------------------------------------------ #

    async def get_sticker_set(self, name: str) -> VarnaStickerSet:
        """Return a sticker set as a :class:`VarnaStickerSet`.

        See: https://core.telegram.org/bots/api#getstickerset
        """
        return self._sticker_set(await self.client.get_sticker_set(name))

    async def get_custom_emoji_stickers(
        self,
        custom_emoji_ids: list[str],
    ) -> list[VarnaSticker]:
        """Return custom emoji stickers by their identifiers.

        See: https://core.telegram.org/bots/api#getcustomemojistickers
        """
        result = await self.client.get_custom_emoji_stickers(custom_emoji_ids)
        return [self._sticker(item) for item in result]

    async def upload_sticker_file(
        self,
        user_id: User,
        sticker: InputFile,
        sticker_format: str,
    ) -> VarnaFile:
        """Upload a sticker file for later use in a sticker set.

        See: https://core.telegram.org/bots/api#uploadstickerfile
        """
        result = await self.client.upload_sticker_file(
            self._user_id(user_id),
            sticker,
            sticker_format,
        )
        return VarnaFile(result, bot=self)

    async def create_new_sticker_set(
        self,
        user_id: User,
        name: str,
        title: str,
        stickers: list[VarnaInputSticker],
        *,
        sticker_type: str | None = None,
        needs_repainting: bool | None = None,
    ) -> bool:
        """Create a new sticker set owned by a user.

        See: https://core.telegram.org/bots/api#createnewstickerset
        """
        return await self.client.create_new_sticker_set(
            self._user_id(user_id),
            name,
            title,
            stickers,
            sticker_type=sticker_type,
            needs_repainting=needs_repainting,
        )

    async def add_sticker_to_set(
        self,
        user_id: User,
        name: str,
        sticker: VarnaInputSticker,
    ) -> bool:
        """Add a new sticker to a set created by the bot.

        See: https://core.telegram.org/bots/api#addstickertoset
        """
        return await self.client.add_sticker_to_set(
            self._user_id(user_id),
            name,
            sticker,
        )

    async def set_sticker_position_in_set(
        self,
        sticker: str,
        position: int,
    ) -> bool:
        """Move a sticker in a set created by the bot to a position.

        See: https://core.telegram.org/bots/api#setstickerpositioninset
        """
        return await self.client.set_sticker_position_in_set(
            sticker,
            position,
        )

    async def delete_sticker_from_set(self, sticker: str) -> bool:
        """Delete a sticker from a set created by the bot.

        See: https://core.telegram.org/bots/api#deletestickerfromset
        """
        return await self.client.delete_sticker_from_set(sticker)

    async def replace_sticker_in_set(
        self,
        user_id: User,
        name: str,
        old_sticker: str,
        sticker: VarnaInputSticker,
    ) -> bool:
        """Replace an existing sticker in a sticker set with a new one.

        See: https://core.telegram.org/bots/api#replacestickerinset
        """
        return await self.client.replace_sticker_in_set(
            self._user_id(user_id),
            name,
            old_sticker,
            sticker,
        )

    async def set_sticker_emoji_list(
        self,
        sticker: str,
        emoji_list: list[str],
    ) -> bool:
        """Change the list of emoji assigned to a sticker.

        See: https://core.telegram.org/bots/api#setstickeremojilist
        """
        return await self.client.set_sticker_emoji_list(
            sticker,
            emoji_list,
        )

    async def set_sticker_keywords(
        self,
        sticker: str,
        *,
        keywords: list[str] | None = None,
    ) -> bool:
        """Change search keywords assigned to a sticker.

        See: https://core.telegram.org/bots/api#setstickerkeywords
        """
        return await self.client.set_sticker_keywords(
            sticker,
            keywords=keywords,
        )

    async def set_sticker_mask_position(
        self,
        sticker: str,
        *,
        mask_position: VarnaMaskPosition | None = None,
    ) -> bool:
        """Change the mask position of a mask sticker.

        See: https://core.telegram.org/bots/api#setstickermaskposition
        """
        return await self.client.set_sticker_mask_position(
            sticker,
            mask_position=mask_position,
        )

    async def set_sticker_set_title(
        self,
        name: str,
        title: str,
    ) -> bool:
        """Set the title of a created sticker set.

        See: https://core.telegram.org/bots/api#setstickersettitle
        """
        return await self.client.set_sticker_set_title(name, title)

    async def set_sticker_set_thumbnail(
        self,
        name: str,
        user_id: User,
        thumbnail: str | InputFile,
        format: str,
    ) -> bool:
        """Set the thumbnail of a regular or mask sticker set.

        See: https://core.telegram.org/bots/api#setstickersetthumbnail
        """
        return await self.client.set_sticker_set_thumbnail(
            name,
            self._user_id(user_id),
            thumbnail,
            format,
        )

    async def set_custom_emoji_sticker_set_thumbnail(
        self,
        name: str,
        *,
        custom_emoji_id: str | None = None,
    ) -> bool:
        """Set the thumbnail of a custom emoji sticker set.

        See: https://core.telegram.org/bots/api#setcustomemojistickersetthumbnail
        """
        return await self.client.set_custom_emoji_sticker_set_thumbnail(
            name,
            custom_emoji_id=custom_emoji_id,
        )

    async def delete_sticker_set(self, name: str) -> bool:
        """Delete a sticker set that was created by the bot.

        See: https://core.telegram.org/bots/api#deletestickerset
        """
        return await self.client.delete_sticker_set(name)

    # ------------------------------------------------------------------ #
    # Chat actions                                                        #
    # ------------------------------------------------------------------ #

    async def send_chat_action(
        self,
        chat: Chat,
        action: str,
        **kwargs: Any,
    ) -> bool:
        """Tell the user that something is happening on the bot's side.

        See: https://core.telegram.org/bots/api#sendchataction
        """
        return await self.client.send_chat_action(
            self._chat_id(chat), action, **kwargs
        )

    # ------------------------------------------------------------------ #
    # Callback queries, inline queries and join requests                  #
    # ------------------------------------------------------------------ #

    async def answer_callback_query(
        self,
        callback_query_id: str,
        *,
        text: str | None = None,
        show_alert: bool | None = None,
        url: str | None = None,
        cache_time: int | None = None,
    ) -> bool:
        """Answer a callback query.

        See: https://core.telegram.org/bots/api#answercallbackquery
        """
        return await self.client.answer_callback_query(
            callback_query_id,
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )

    async def answer_inline_query(
        self,
        inline_query_id: str,
        results: list[InlineQueryResult],
        *,
        cache_time: int | None = None,
        is_personal: bool | None = None,
        next_offset: str | None = None,
        button: InlineQueryResultsButton | None = None,
    ) -> bool:
        """Answer an inline query.

        See: https://core.telegram.org/bots/api#answerinlinequery
        """
        return await self.client.answer_inline_query(
            inline_query_id,
            results,
            cache_time=cache_time,
            is_personal=is_personal,
            next_offset=next_offset,
            button=button,
        )

    async def approve_chat_join_request(self, chat: Chat, user: User) -> bool:
        """Approve a chat join request.

        See: https://core.telegram.org/bots/api#approvechatjoinrequest
        """
        return await self.client.approve_chat_join_request(
            self._chat_id(chat), self._user_id(user)
        )

    async def decline_chat_join_request(self, chat: Chat, user: User) -> bool:
        """Decline a chat join request.

        See: https://core.telegram.org/bots/api#declinechatjoinrequest
        """
        return await self.client.decline_chat_join_request(
            self._chat_id(chat), self._user_id(user)
        )

    # ------------------------------------------------------------------ #
    # Editing and deleting messages                                       #
    # ------------------------------------------------------------------ #

    async def edit_message_text(
        self,
        chat: Chat,
        message_id: int,
        text: str,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Edit the text of a message and return it as a :class:`VarnaMessage`.

        See: https://core.telegram.org/bots/api#editmessagetext
        """
        return self._message(
            await self.client.edit_message_text(
                self._chat_id(chat), message_id, text, **kwargs
            )
        )

    async def edit_message_reply_markup(
        self,
        *,
        chat_id: Chat | None = None,
        message_id: int | None = None,
        inline_message_id: str | None = None,
        reply_markup: InlineKeyboardMarkup | dict[str, Any] | None = None,
    ) -> VarnaMessage | bool:
        """Edit only the reply markup of a message.

        Passing ``reply_markup=None`` removes the current inline keyboard.

        When editing by ``inline_message_id`` the API may return ``True``
        instead of a message object; in that case ``True`` is returned.

        See: https://core.telegram.org/bots/api#editmessagereplymarkup
        """
        result = await self.client.edit_message_reply_markup(
            chat_id=self._chat_id(chat_id) if chat_id is not None else None,
            message_id=message_id,
            inline_message_id=inline_message_id,
            reply_markup=reply_markup,
        )
        if isinstance(result, dict):
            return self._message(result)
        return result

    async def edit_message_caption(
        self,
        chat: Chat,
        message_id: int,
        caption: str,
        **kwargs: Any,
    ) -> VarnaMessage:
        """Edit the caption of a media message.

        See: https://core.telegram.org/bots/api#editmessagecaption
        """
        return self._message(
            await self.client.edit_message_caption(
                self._chat_id(chat), message_id, caption, **kwargs
            )
        )

    async def delete_message(self, chat: Chat, message_id: int) -> bool:
        """Delete a message.

        See: https://core.telegram.org/bots/api#deletemessage
        """
        return await self.client.delete_message(
            self._chat_id(chat), message_id
        )

    async def set_message_reaction(
        self,
        chat: Chat,
        message_id: int,
        reaction: list[ReactionType] | None = None,
        *,
        is_big: bool | None = None,
    ) -> bool:
        """Change the chosen reactions on a message.

        ``reaction`` is a list of reaction types, each of them either a raw
        payload dictionary or a :class:`VarnaReactionType` object (``emoji``,
        ``custom_emoji`` or ``paid``). Pass an empty list to remove all
        reactions from the message.

        See: https://core.telegram.org/bots/api#setmessagereaction
        """
        return await self.client.set_message_reaction(
            self._chat_id(chat),
            message_id,
            reaction,
            is_big=is_big,
        )

    # ------------------------------------------------------------------ #
    # Chats and members                                                   #
    # ------------------------------------------------------------------ #

    async def get_chat(self, chat: Chat) -> VarnaChatFullInfo:
        """Return up-to-date information about a chat.

        See: https://core.telegram.org/bots/api#getchat
        """
        return VarnaChatFullInfo(
            await self.client.get_chat(self._chat_id(chat)),
            bot=self,
        )

    async def create_chat_invite_link(
        self,
        chat: Chat,
        *,
        name: str | None = None,
        expire_date: int | None = None,
        member_limit: int | None = None,
        creates_join_request: bool | None = None,
    ) -> VarnaChatInviteLink:
        """Create an additional invite link for a chat.

        See: https://core.telegram.org/bots/api#createchatinvitelink
        """
        result = await self.client.create_chat_invite_link(
            self._chat_id(chat),
            name=name,
            expire_date=expire_date,
            member_limit=member_limit,
            creates_join_request=creates_join_request,
        )
        return self._chat_invite_link(result)

    async def edit_chat_invite_link(
        self,
        chat: Chat,
        invite_link: str,
        *,
        name: str | None = None,
        expire_date: int | None = None,
        member_limit: int | None = None,
        creates_join_request: bool | None = None,
    ) -> VarnaChatInviteLink:
        """Edit a non-primary invite link created by the bot.

        See: https://core.telegram.org/bots/api#editchatinvitelink
        """
        result = await self.client.edit_chat_invite_link(
            self._chat_id(chat),
            invite_link,
            name=name,
            expire_date=expire_date,
            member_limit=member_limit,
            creates_join_request=creates_join_request,
        )
        return self._chat_invite_link(result)

    async def revoke_chat_invite_link(
        self,
        chat: Chat,
        invite_link: str,
    ) -> VarnaChatInviteLink:
        """Revoke an invite link created by the bot.

        See: https://core.telegram.org/bots/api#revokechatinvitelink
        """
        result = await self.client.revoke_chat_invite_link(
            self._chat_id(chat),
            invite_link,
        )
        return self._chat_invite_link(result)

    async def get_chat_administrators(
        self,
        chat: Chat,
        *,
        return_bots: bool | None = None,
    ) -> list[VarnaChatMember]:
        """Return the list of administrators in a chat.

        See: https://core.telegram.org/bots/api#getchatadministrators
        """
        result = await self.client.get_chat_administrators(
            self._chat_id(chat),
            return_bots=return_bots,
        )
        return [self._chat_member(item) for item in result]

    async def get_chat_member_count(self, chat: Chat) -> int:
        """Return the number of members in a chat.

        See: https://core.telegram.org/bots/api#getchatmembercount
        """
        return await self.client.get_chat_member_count(self._chat_id(chat))

    async def get_chat_member(self, chat: Chat, user: User) -> VarnaChatMember:
        """Return information about a member of a chat.

        See: https://core.telegram.org/bots/api#getchatmember
        """
        result = await self.client.get_chat_member(
            self._chat_id(chat), self._user_id(user)
        )
        return self._chat_member(result)

    async def get_user_personal_chat_messages(
        self,
        user: User,
        limit: int,
    ) -> list[VarnaMessage]:
        """Return the last messages from a user's personal chat.

        See: https://core.telegram.org/bots/api#getuserpersonalchatmessages
        """
        result = await self.client.get_user_personal_chat_messages(
            self._user_id(user), limit
        )
        return [self._message(item) for item in result]

    # ------------------------------------------------------------------ #
    # Ephemeral messages                                                  #
    # ------------------------------------------------------------------ #

    async def edit_ephemeral_message_text(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        text: str,
        **kwargs: Any,
    ) -> bool:
        """Edit the text of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagetext
        """
        return await self.client.edit_ephemeral_message_text(
            self._chat_id(chat),
            self._user_id(receiver_user_id),
            ephemeral_message_id,
            text,
            **kwargs,
        )

    async def edit_ephemeral_message_media(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        media: Any,
        **kwargs: Any,
    ) -> bool:
        """Edit the media of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagemedia
        """
        return await self.client.edit_ephemeral_message_media(
            self._chat_id(chat),
            self._user_id(receiver_user_id),
            ephemeral_message_id,
            media,
            **kwargs,
        )

    async def edit_ephemeral_message_caption(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        *,
        caption: str | None = None,
        parse_mode: str | None = None,
        caption_entities: list[MessageEntityDict] | None = None,
        reply_markup: InlineKeyboardMarkup | dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> bool:
        """Edit the caption of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagecaption
        """
        return await self.client.edit_ephemeral_message_caption(
            self._chat_id(chat),
            self._user_id(receiver_user_id),
            ephemeral_message_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            reply_markup=reply_markup,
            **kwargs,
        )

    async def edit_ephemeral_message_reply_markup(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        *,
        reply_markup: InlineKeyboardMarkup | dict[str, Any] | None = None,
    ) -> bool:
        """Edit only the reply markup of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagereplymarkup
        """
        return await self.client.edit_ephemeral_message_reply_markup(
            self._chat_id(chat),
            self._user_id(receiver_user_id),
            ephemeral_message_id,
            reply_markup=reply_markup,
        )

    async def delete_ephemeral_message(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
    ) -> bool:
        """Delete an ephemeral message.

        See: https://core.telegram.org/bots/api#deleteephemeralmessage
        """
        return await self.client.delete_ephemeral_message(
            self._chat_id(chat),
            self._user_id(receiver_user_id),
            ephemeral_message_id,
        )

    # ------------------------------------------------------------------ #
    # Bot metadata and command menu                                       #
    # ------------------------------------------------------------------ #

    async def get_me(self) -> VarnaBotFullInfo:
        """Return information about the bot itself as a :class:`VarnaBotFullInfo`.

        See: https://core.telegram.org/bots/api#getme
        """
        return VarnaBotFullInfo(await self.client.get_me(), bot=self)

    async def set_my_settings(
        self,
        *,
        supports_inline_queries: bool | None = None,
        inline_query_placeholder: str | None = None,
        needs_inline_query_location: bool | None = None,
        inline_feedback_share_denominator: int | None = None,
        can_join_groups: bool | None = None,
        can_read_all_group_messages: bool | None = None,
        can_connect_to_business: bool | None = None,
        can_manage_bots: bool | None = None,
        supports_guest_queries: bool | None = None,
        supports_join_request_queries: bool | None = None,
        has_topics_enabled: bool | None = None,
        allows_users_to_create_topics: bool | None = None,
        has_topic_sidebar: bool | None = None,
        can_communicate_with_bots: bool | None = None,
        callback_query_mode: str | None = None,
    ) -> bool:
        """Change the bot's settings.

        Settings that aren't specified remain unchanged.

        See: https://core.telegram.org/bots/api#setmysettings
        """
        return await self.client.set_my_settings(
            supports_inline_queries=supports_inline_queries,
            inline_query_placeholder=inline_query_placeholder,
            needs_inline_query_location=needs_inline_query_location,
            inline_feedback_share_denominator=inline_feedback_share_denominator,
            can_join_groups=can_join_groups,
            can_read_all_group_messages=can_read_all_group_messages,
            can_connect_to_business=can_connect_to_business,
            can_manage_bots=can_manage_bots,
            supports_guest_queries=supports_guest_queries,
            supports_join_request_queries=supports_join_request_queries,
            has_topics_enabled=has_topics_enabled,
            allows_users_to_create_topics=allows_users_to_create_topics,
            has_topic_sidebar=has_topic_sidebar,
            can_communicate_with_bots=can_communicate_with_bots,
            callback_query_mode=callback_query_mode,
        )

    async def set_my_commands(
        self,
        commands: list[VarnaBotCommand],
        *,
        scope: VarnaBotCommandScope | None = None,
        language_code: str | None = None,
    ) -> bool:
        """Set the bot's command menu, globally or for a scope.

        See: https://core.telegram.org/bots/api#setmycommands
        """
        return await self.client.set_my_commands(
            commands,
            scope=scope,
            language_code=language_code,
        )

    async def delete_my_commands(
        self,
        *,
        scope: VarnaBotCommandScope | None = None,
        language_code: str | None = None,
    ) -> bool:
        """Delete the bot's command menu for a scope and language.

        See: https://core.telegram.org/bots/api#deletemycommands
        """
        return await self.client.delete_my_commands(
            scope=scope,
            language_code=language_code,
        )

    async def get_my_commands(
        self,
        *,
        scope: VarnaBotCommandScope | None = None,
        language_code: str | None = None,
    ) -> list[VarnaBotCommand]:
        """Return the bot's command menu for a scope and language.

        See: https://core.telegram.org/bots/api#getmycommands
        """
        result = await self.client.get_my_commands(
            scope=scope,
            language_code=language_code,
        )
        return [
            VarnaBotCommand(
                item['command'],
                item['description'],
                is_ephemeral=item.get('is_ephemeral'),
            )
            for item in result
        ]

    async def set_my_name(
        self,
        *,
        name: str | None = None,
        language_code: str | None = None,
    ) -> bool:
        """Change the bot's name.

        See: https://core.telegram.org/bots/api#setmyname
        """
        return await self.client.set_my_name(
            name=name,
            language_code=language_code,
        )

    async def get_my_name(
        self,
        *,
        language_code: str | None = None,
    ) -> VarnaBotName:
        """Return the current bot name for a language.

        See: https://core.telegram.org/bots/api#getmyname
        """
        return VarnaBotName(
            await self.client.get_my_name(language_code=language_code)
        )

    async def set_my_description(
        self,
        *,
        description: str | None = None,
        language_code: str | None = None,
    ) -> bool:
        """Change the bot's description.

        See: https://core.telegram.org/bots/api#setmydescription
        """
        return await self.client.set_my_description(
            description=description,
            language_code=language_code,
        )

    async def get_my_description(
        self,
        *,
        language_code: str | None = None,
    ) -> VarnaBotDescription:
        """Return the current bot description for a language.

        See: https://core.telegram.org/bots/api#getmydescription
        """
        return VarnaBotDescription(
            await self.client.get_my_description(language_code=language_code)
        )

    async def set_my_short_description(
        self,
        *,
        short_description: str | None = None,
        language_code: str | None = None,
    ) -> bool:
        """Change the bot's short description.

        See: https://core.telegram.org/bots/api#setmyshortdescription
        """
        return await self.client.set_my_short_description(
            short_description=short_description,
            language_code=language_code,
        )

    async def get_my_short_description(
        self,
        *,
        language_code: str | None = None,
    ) -> VarnaBotShortDescription:
        """Return the current bot short description for a language.

        See: https://core.telegram.org/bots/api#getmyshortdescription
        """
        return VarnaBotShortDescription(
            await self.client.get_my_short_description(
                language_code=language_code
            )
        )

    async def set_my_profile_photo(
        self,
        photo: InputProfilePhoto,
    ) -> bool:
        """Change the bot's profile photo.

        See: https://core.telegram.org/bots/api#setmyprofilephoto
        """
        return await self.client.set_my_profile_photo(photo)

    async def remove_my_profile_photo(self) -> bool:
        """Remove the bot's profile photo.

        See: https://core.telegram.org/bots/api#removemyprofilephoto
        """
        return await self.client.remove_my_profile_photo()

    # ------------------------------------------------------------------ #
    # Polling                                                            #
    # ------------------------------------------------------------------ #

    async def _drop_pending_updates(self) -> int | None:
        """Confirm and discard the updates queued before this run started.

        Asking Telegram for the last pending update with ``offset=-1``
        confirms every older update without dispatching it. The returned
        offset makes the next poll start right after that last update.

        Returns:
            The offset to resume from, or ``None`` when there was nothing
            pending or the drain failed.
        """
        try:
            updates = await self.client.get_updates(
                offset=-1,
                limit=1,
                timeout=0,
            )
        except TelegramError as exc:
            logger.warning('failed to drop pending updates: %s', exc)
            return None

        if not updates:
            return None
        return updates[-1]['update_id'] + 1

    async def run(
        self,
        *,
        timeout: int = 10,
        limit: int = 100,
        drop_pending_updates: bool = False,
    ) -> None:
        """Start long polling and process updates forever.

        Args:
            timeout: Long-polling timeout in seconds.
            limit: Maximum number of updates returned per request.
            drop_pending_updates: If True, discard updates queued before this
                run started (for example stale callback queries from a
                previous run) and start polling from the latest update.
        """
        offset: int | None = None
        if drop_pending_updates:
            offset = await self._drop_pending_updates()

        logger.info('starting long polling')

        while True:
            try:
                updates = await self.client.get_updates(
                    offset=offset,
                    limit=limit,
                    timeout=timeout,
                )
            except TelegramError as exc:
                logger.error(f'getUpdates failed: {exc}')
                await asyncio.sleep(1)
                continue

            for raw_update in updates:
                offset = raw_update['update_id'] + 1
                try:
                    await self.process_update(raw_update)
                except Exception as err:  # noqa: BLE001
                    logger.exception('error while processing update: %s', err)
