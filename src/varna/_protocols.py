"""Structural protocol implemented by :class:`VarnaBot`.

Models depend on this protocol instead of importing ``VarnaBot`` or
``VarnaClient`` directly. That keeps them decoupled from the concrete
classes and makes them trivial to test with lightweight fakes.
"""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Optional,
    Protocol,
    Union,
    runtime_checkable,
)

if TYPE_CHECKING:
    from varna.models import VarnaChat, VarnaUser

# Local alias so this module does not need to import ``varna.client``.
ChatIdOrUsername = Union[int, str]

# A chat accepted by the high-level facade: a ``VarnaChat`` or a raw chat id.
Chat = Union[ChatIdOrUsername, 'VarnaChat']
# A user accepted by the high-level facade: a ``VarnaUser`` or a raw user id.
User = Union[int, 'VarnaUser']


@runtime_checkable
class BotLike(Protocol):
    """Async facade implemented by ``VarnaBot``.

    The concrete ``VarnaBot`` returns ``Varna*`` model objects and accepts
    both model objects and scalar ids. This protocol uses ``Any`` for returns
    and for complex parameters so it does not need to import the models at
    runtime.

    The protocol is ``runtime_checkable`` so tests can verify that a bot (or
    a fake) conforms with ``isinstance(obj, BotLike)``.
    """

    async def send_message(
        self, chat: Chat, text: str, **kwargs: Any
    ) -> Any: ...

    async def send_photo(
        self, chat: Chat, photo: Any, **kwargs: Any
    ) -> Any: ...

    async def send_document(
        self, chat: Chat, document: Any, **kwargs: Any
    ) -> Any: ...

    async def send_audio(
        self, chat: Chat, audio: Any, **kwargs: Any
    ) -> Any: ...

    async def send_video(
        self, chat: Chat, video: Any, **kwargs: Any
    ) -> Any: ...

    async def send_voice(
        self, chat: Chat, voice: Any, **kwargs: Any
    ) -> Any: ...

    async def send_animation(
        self, chat: Chat, animation: Any, **kwargs: Any
    ) -> Any: ...

    async def send_sticker(
        self, chat: Chat, sticker: Any, **kwargs: Any
    ) -> Any: ...

    async def send_media_group(
        self, chat: Chat, media: Any, **kwargs: Any
    ) -> Any: ...

    async def edit_message_text(
        self,
        chat: Chat,
        message_id: int,
        text: str,
        **kwargs: Any,
    ) -> Any: ...

    async def edit_message_reply_markup(
        self,
        *,
        chat_id: Optional[Chat] = None,
        message_id: Optional[int] = None,
        inline_message_id: Optional[str] = None,
        reply_markup: Any = None,
    ) -> Any: ...

    async def edit_message_caption(
        self,
        chat: Chat,
        message_id: int,
        caption: str,
        **kwargs: Any,
    ) -> Any: ...

    async def delete_message(
        self, chat: Chat, message_id: int
    ) -> bool: ...

    async def set_message_reaction(
        self,
        chat: Chat,
        message_id: int,
        reaction: Any = None,
        *,
        is_big: Optional[bool] = None,
    ) -> bool: ...

    async def answer_callback_query(
        self,
        callback_query_id: str,
        *,
        text: Optional[str] = None,
        show_alert: Optional[bool] = None,
        url: Optional[str] = None,
        cache_time: Optional[int] = None,
    ) -> bool: ...

    async def answer_inline_query(
        self,
        inline_query_id: str,
        results: Any,
        *,
        cache_time: Optional[int] = None,
        is_personal: Optional[bool] = None,
        next_offset: Optional[str] = None,
        button: Any = None,
    ) -> bool: ...

    async def approve_chat_join_request(
        self, chat: Chat, user: User
    ) -> bool: ...

    async def decline_chat_join_request(
        self, chat: Chat, user: User
    ) -> bool: ...

    async def send_chat_action(
        self, chat: Chat, action: str, **kwargs: Any
    ) -> bool: ...

    async def get_chat_member(
        self, chat: Chat, user: User
    ) -> Any: ...

    async def get_file(self, file_id: str) -> Any: ...

    async def download_file(
        self, file_path: str, *, request_timeout: float = 60.0
    ) -> bytes: ...

    async def edit_ephemeral_message_text(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        text: str,
        **kwargs: Any,
    ) -> bool: ...

    async def edit_ephemeral_message_media(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        media: Any,
        **kwargs: Any,
    ) -> bool: ...

    async def edit_ephemeral_message_caption(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        **kwargs: Any,
    ) -> bool: ...

    async def edit_ephemeral_message_reply_markup(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
        *,
        reply_markup: Any = None,
    ) -> bool: ...

    async def delete_ephemeral_message(
        self,
        chat: Chat,
        receiver_user_id: User,
        ephemeral_message_id: int,
    ) -> bool: ...
