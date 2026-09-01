"""VarnaBot: ties together the client and the event listeners."""

from __future__ import annotations

import asyncio
from typing import Any, Optional, Type

from varna.client import ChatIdOrUsername, TelegramError, VarnaClient
from varna.event import EventListener, EventType
from varna.log import logger
from varna.models import (
    VarnaBotCommand,
    VarnaBotCommandScope,
    VarnaCallbackQuery,
    VarnaChat,
    VarnaChatJoinRequest,
    VarnaChatMember,
    VarnaInlineQuery,
    VarnaMessage,
    VarnaUpdate,
)


class VarnaBot:
    """Poll updates from Telegram and dispatch them to registered listeners."""

    def __init__(
        self,
        token: Optional[str] = None,
        *,
        client: Optional[VarnaClient] = None,
        base_url: Optional[str] = None,
        listeners: Optional[list[Type[Any]]] = None,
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
            if base_url is not None:
                self.client = VarnaClient(token, base_url=base_url)
            else:
                self.client = VarnaClient(token)
        else:
            raise ValueError('a token or a client is required')

        self.listener_classes: list[Type[Any]] = []
        for listener in listeners or []:
            self.add_listener(listener)

    # ------------------------------------------------------------------ #
    # Listener registration                                               #
    # ------------------------------------------------------------------ #

    def add_listener(self, cls: Type[Any]) -> None:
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

        media_types = (
            ('photo', EventType.PHOTO),
            ('document', EventType.DOCUMENT),
            ('video', EventType.VIDEO),
            ('animation', EventType.ANIMATION),
            ('audio', EventType.AUDIO),
            ('voice', EventType.VOICE),
            ('sticker', EventType.STICKER),
            ('dice', EventType.DICE),
            ('new_chat_members', EventType.NEW_CHAT_MEMBERS),
        )
        for key, event_type in media_types:
            if key in raw:
                return [event_type]

        if message.command is not None:
            return [EventType.COMMAND]

        if message.text is not None:
            if message.text.startswith('#'):
                return [EventType.HASHTAG]
            return [EventType.TEXT]

        return []

    async def process_message(self, message: VarnaMessage) -> None:
        """Dispatch a single message to every matching listener."""
        for event_type in self._event_types_for(message):
            for handler in self.event_listener.listeners.get(
                event_type, {}
            ).values():
                await handler(message)

    async def process_callback_query(
        self,
        callback_query: VarnaCallbackQuery,
    ) -> None:
        """Dispatch a callback query to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.CALLBACK_QUERY, {}
        ).values():
            await handler(callback_query)

    async def process_inline_query(
        self,
        inline_query: VarnaInlineQuery,
    ) -> None:
        """Dispatch an inline query to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.INLINE_QUERY, {}
        ).values():
            await handler(inline_query)

    async def process_chat_join_request(
        self,
        chat_join_request: VarnaChatJoinRequest,
    ) -> None:
        """Dispatch a chat join request to every matching listener."""
        for handler in self.event_listener.listeners.get(
            EventType.CHAT_JOIN_REQUEST, {}
        ).values():
            await handler(chat_join_request)

    async def process_update(self, raw_update: dict) -> None:
        """Build a :class:`VarnaUpdate` and dispatch its contents."""
        update = VarnaUpdate(raw_update, client=self.client)
        for message in update.messages():
            await self.process_message(message)
        if update.callback_query is not None:
            await self.process_callback_query(update.callback_query)
        if update.inline_query is not None:
            await self.process_inline_query(update.inline_query)
        if update.chat_join_request is not None:
            await self.process_chat_join_request(update.chat_join_request)

    # ------------------------------------------------------------------ #
    # Command menu helpers                                                #
    # ------------------------------------------------------------------ #

    async def set_my_commands(
        self,
        commands: list[VarnaBotCommand],
        *,
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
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
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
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
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Return the bot's command menu for a scope and language.

        See: https://core.telegram.org/bots/api#getmycommands
        """
        return await self.client.get_my_commands(
            scope=scope,
            language_code=language_code,
        )

    # ------------------------------------------------------------------ #
    # Chat and member helpers                                            #
    # ------------------------------------------------------------------ #

    async def get_chat(self, chat_id: ChatIdOrUsername) -> VarnaChat:
        """Return up-to-date information about a chat.

        See: https://core.telegram.org/bots/api#getchat
        """
        result = await self.client.get_chat(chat_id)
        return VarnaChat(result)

    async def get_chat_administrators(
        self,
        chat_id: ChatIdOrUsername,
        *,
        return_bots: Optional[bool] = None,
    ) -> list[VarnaChatMember]:
        """Return the list of administrators in a chat.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target supergroup or channel in the format ``@username``.
            return_bots: Pass ``True`` to additionally receive all bots that
                are administrators of the chat. By default, bots other than
                the current bot are omitted.

        See: https://core.telegram.org/bots/api#getchatadministrators
        """
        result = await self.client.get_chat_administrators(
            chat_id,
            return_bots=return_bots,
        )
        return [VarnaChatMember(item) for item in result]

    async def get_chat_member_count(self, chat_id: ChatIdOrUsername) -> int:
        """Return the number of members in a chat.

        See: https://core.telegram.org/bots/api#getchatmembercount
        """
        return await self.client.get_chat_member_count(chat_id)

    async def get_chat_member(
        self,
        chat_id: ChatIdOrUsername,
        user_id: int,
    ) -> VarnaChatMember:
        """Return information about a member of a chat.

        See: https://core.telegram.org/bots/api#getchatmember
        """
        result = await self.client.get_chat_member(chat_id, user_id)
        return VarnaChatMember(result)

    async def get_user_personal_chat_messages(
        self,
        user_id: int,
        limit: int,
    ) -> list[VarnaMessage]:
        """Return the last messages from a user's personal chat.

        Args:
            user_id: Unique identifier for the target user.
            limit: The maximum number of messages to return; 1-20.

        See: https://core.telegram.org/bots/api#getuserpersonalchatmessages
        """
        result = await self.client.get_user_personal_chat_messages(
            user_id,
            limit,
        )
        return [VarnaMessage(item, client=self.client) for item in result]

    # ------------------------------------------------------------------ #
    # Polling                                                            #
    # ------------------------------------------------------------------ #

    async def run(self, *, timeout: int = 10, limit: int = 100) -> None:
        """Start long polling and process updates forever."""
        offset: Optional[int] = None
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
                except Exception:
                    logger.exception('error while processing update')
