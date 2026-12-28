"""Asynchronous Telegram Bot API client.

The client is built only on the standard library: blocking HTTP requests are
performed with :mod:`http.client` and dispatched from the event loop through
:func:`asyncio.to_thread`.

Reference: https://core.telegram.org/bots/api
"""

from __future__ import annotations

import asyncio
import http.client
import json
import uuid
from typing import TYPE_CHECKING, Any, Optional, Required, TypedDict, Union
from urllib.parse import urlparse

from varna.input_file import InputFile, PhotoInput, to_input_file

if TYPE_CHECKING:
    from varna.models import (
        ForceReply,
        InlineKeyboardMarkup,
        InlineQueryResult,
        InlineQueryResultsButton,
        InputMedia,
        InputProfilePhoto,
        ReplyKeyboardMarkup,
        ReplyKeyboardRemove,
        VarnaBotCommand,
        VarnaBotCommandScope,
        VarnaInputSticker,
        VarnaMaskPosition,
        VarnaReactionType,
    )

DEFAULT_BASE_URL = 'https://api.telegram.org'
DEFAULT_REQUEST_TIMEOUT = 60.0

# A ``chat_id`` accepts either a numeric chat id or a ``@username``.
ChatIdOrUsername = Union[int, str]


class MessageEntityDict(TypedDict, total=False):
    """Typed payload for a message entity.

    See: https://core.telegram.org/bots/api#messageentity
    """

    type: Required[str]
    offset: Required[int]
    length: Required[int]
    url: str
    user: dict[str, Any]
    language: str
    custom_emoji_id: str


class ReplyParametersDict(TypedDict, total=False):
    """Typed payload for ``reply_parameters``.

    See: https://core.telegram.org/bots/api#replyparameters
    """

    message_id: int
    chat_id: ChatIdOrUsername
    allow_sending_without_reply: bool
    quote: str
    quote_parse_mode: str
    quote_entities: list[MessageEntityDict]
    quote_position: int
    ephemeral_message_id: int


class SuggestedPostParametersDict(TypedDict, total=False):
    """Typed payload for ``suggested_post_parameters``.

    See: https://core.telegram.org/bots/api#suggestedpostparameters
    """

    name: str
    message_text: str
    parse_mode: str
    entities: list[MessageEntityDict]
    disable_web_page_preview: bool
    reply_to_message_id: int


class ReactionTypeDict(TypedDict, total=False):
    """Typed payload for a reaction type.

    See: https://core.telegram.org/bots/api#reactiontype
    """

    type: Required[str]
    emoji: str
    custom_emoji_id: str


# A reaction type accepted by ``setMessageReaction``: either a raw payload
# dictionary or a :class:`VarnaReactionType` object.
ReactionType = Union[ReactionTypeDict, 'VarnaReactionType']


def _to_jsonable(value: Any) -> Any:
    """Convert a value into JSON-native data.

    Objects with a ``to_dict`` method (such as the inline keyboard helpers)
    are serialized recursively.
    """
    if hasattr(value, 'to_dict'):
        return value.to_dict()
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    return value


def _contains_input_file(value: Any) -> bool:
    """Return True if ``value`` contains an :class:`InputFile` anywhere."""
    if isinstance(value, InputFile):
        return True
    if isinstance(value, dict):
        return any(_contains_input_file(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_input_file(item) for item in value)
    if hasattr(value, 'to_dict'):
        return _contains_input_file(value.to_dict())
    return False


def _multipart_parts(
    params: dict[str, Any],
) -> list[tuple[str, Optional[str], Optional[str], bytes]]:
    """Encode request parameters as multipart/form-data parts.

    Top-level :class:`InputFile` values are sent as file parts using the
    parameter name. Nested :class:`InputFile` values are sent as file parts
    named ``<key><n>`` and referenced from their enclosing JSON value with
    ``attach://<name>``, following the Bot API convention.

    Returns:
        A list of ``(name, filename, content_type, data)`` tuples. Field
        parts use ``None`` for ``filename`` and ``content_type``.
    """
    parts: list[tuple[str, Optional[str], Optional[str], bytes]] = []
    attach_counter = 0

    def transform(value: Any, field_prefix: str) -> Any:
        nonlocal attach_counter
        if isinstance(value, InputFile):
            name = f'{field_prefix}{attach_counter}'
            attach_counter += 1
            parts.append((name, value.filename, value.content_type, value.read()))
            return f'attach://{name}'
        if isinstance(value, dict):
            return {
                key: transform(item, field_prefix)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [transform(item, field_prefix) for item in value]
        if hasattr(value, 'to_dict'):
            return transform(value.to_dict(), field_prefix)
        return _to_jsonable(value)

    for key, value in params.items():
        if value is None:
            continue
        if isinstance(value, InputFile):
            parts.append((key, value.filename, value.content_type, value.read()))
        else:
            transformed = transform(value, key)
            if isinstance(transformed, bool):
                data = b'true' if transformed else b'false'
            elif isinstance(transformed, (int, float)):
                data = str(transformed).encode('utf-8')
            elif isinstance(transformed, str):
                # Simple string fields must be sent verbatim so characters
                # such as newlines survive the multipart round trip.
                data = transformed.encode('utf-8')
            elif transformed is None:
                data = b''
            else:
                data = json.dumps(
                    transformed, ensure_ascii=False
                ).encode('utf-8')
            parts.append((key, None, None, data))

    return parts


def _encode_multipart(
    parts: list[tuple[str, Optional[str], Optional[str], bytes]],
    boundary: str,
) -> bytes:
    """Encode multipart parts into a single request body."""
    chunks: list[bytes] = []

    for name, filename, content_type, data in parts:
        chunks.append(f'--{boundary}\r\n'.encode('utf-8'))
        if filename is not None:
            chunks.append(
                (
                    f'Content-Disposition: form-data; name="{name}"; '
                    f'filename="{filename}"\r\n'
                ).encode('utf-8')
            )
            chunks.append(
                f'Content-Type: {content_type}\r\n\r\n'.encode('utf-8')
            )
        else:
            chunks.append(
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                .encode('utf-8')
            )
        chunks.append(data)
        chunks.append(b'\r\n')

    chunks.append(f'--{boundary}--\r\n'.encode('utf-8'))
    return b''.join(chunks)


class TelegramError(Exception):
    """Raised when the Telegram API returns an error response."""

    def __init__(
        self,
        message: str,
        *,
        error_code: Optional[int] = None,
        description: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.description = description

    @classmethod
    def from_response(cls, data: dict[str, Any]) -> TelegramError:
        """Build the exception from an API error payload."""
        description = data.get('description', 'unknown error')
        error_code = data.get('error_code')
        if error_code is not None:
            message = f'[{error_code}] {description}'
        else:
            message = description
        return cls(
            message,
            error_code=error_code,
            description=description,
        )


class VarnaClient:
    """Manage network I/O and JSON (de)serialization for the Bot API.

    The client exposes one async method per Bot API endpoint and returns raw
    JSON dictionaries. Parsing responses into model objects is left to
    :class:`VarnaBot`.
    """

    def __init__(
        self,
        token: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
    ) -> None:
        """Create a client for the given bot token.

        Args:
            token: Bot token obtained from BotFather.
            base_url: API base URL (useful for local Bot API servers).

        Raises:
            ValueError: If ``token`` is empty.
        """
        if not token:
            raise ValueError('token must not be empty')

        self.token = token
        self.base_url = base_url.rstrip('/')

    # ------------------------------------------------------------------ #
    # Low level helpers                                                   #
    # ------------------------------------------------------------------ #

    def _method_url(self, method: str) -> str:
        """Build the URL for a Bot API method."""
        return f'{self.base_url}/bot{self.token}/{method}'

    def _post(
        self,
        url: str,
        body: bytes,
        timeout: float,
        *,
        content_type: str = 'application/json',
    ) -> tuple[int, str]:
        """Perform a blocking HTTP/HTTPS POST request.

        Returns:
            A ``(status_code, response_text)`` tuple.
        """
        parsed = urlparse(url)
        connection_cls = (
            http.client.HTTPSConnection
            if parsed.scheme == 'https'
            else http.client.HTTPConnection
        )
        default_port = 443 if parsed.scheme == 'https' else 80
        connection = connection_cls(
            parsed.hostname or '',
            parsed.port or default_port,
            timeout=timeout,
        )
        try:
            connection.request(
                'POST',
                parsed.path,
                body=body,
                headers={
                    'Content-Type': content_type,
                    'Connection': 'close',
                },
            )
            response = connection.getresponse()
            return response.status, response.read().decode('utf-8')
        finally:
            connection.close()

    def _get(self, url: str, timeout: float) -> tuple[int, bytes]:
        """Perform a blocking HTTP/HTTPS GET request.

        Returns:
            A ``(status_code, response_body)`` tuple.
        """
        parsed = urlparse(url)
        connection_cls = (
            http.client.HTTPSConnection
            if parsed.scheme == 'https'
            else http.client.HTTPConnection
        )
        default_port = 443 if parsed.scheme == 'https' else 80
        connection = connection_cls(
            parsed.hostname or '',
            parsed.port or default_port,
            timeout=timeout,
        )
        try:
            connection.request(
                'GET',
                parsed.path,
                headers={'Connection': 'close'},
            )
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def _file_url(self, file_path: str) -> str:
        """Build the download URL for a ``file_path`` returned by getFile."""
        return f'{self.base_url}/file/bot{self.token}/{file_path}'

    async def api_request(
        self,
        method: str,
        *,
        request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
        **params: Any,
    ) -> dict[str, Any]:
        """Call a Bot API method and return the full JSON response.

        Args:
            method: Bot API method name (e.g. ``sendMessage``).
            request_timeout: HTTP timeout in seconds.
            **params: Method parameters; ``None`` values are omitted.

        Returns:
            The full JSON response dictionary.

        Raises:
            TelegramError: If the API returns ``ok: false`` or the HTTP
                request fails.
        """
        url = self._method_url(method)
        filtered = {
            key: value
            for key, value in params.items()
            if value is not None
        }

        if _contains_input_file(filtered):
            boundary = uuid.uuid4().hex
            parts = _multipart_parts(filtered)
            body = _encode_multipart(parts, boundary)
            content_type = f'multipart/form-data; boundary={boundary}'
            status, raw = await asyncio.to_thread(
                self._post, url, body, request_timeout,
                content_type=content_type,
            )
        else:
            body = json.dumps(
                {key: _to_jsonable(value) for key, value in filtered.items()},
            ).encode('utf-8')
            status, raw = await asyncio.to_thread(
                self._post, url, body, request_timeout
            )

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None

        if isinstance(data, dict) and data.get('ok') is False:
            raise TelegramError.from_response(data)

        if status != 200:
            raise TelegramError(f'HTTP {status}: {raw}', error_code=status)

        if not isinstance(data, dict):
            raise TelegramError('invalid JSON response from the Telegram API')

        return data

    # ------------------------------------------------------------------ #
    # Convenience methods                                                 #
    # ------------------------------------------------------------------ #

    async def send_message(
        self,
        chat_id: ChatIdOrUsername,
        text: str,
        *,
        reply_to_message_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a text message.

        ``receiver_user_id`` and ``callback_query_id`` are used to send an
        ephemeral message that is visible only to a specific user.

        See: https://core.telegram.org/bots/api#sendmessage
        """
        response = await self.api_request(
            'sendMessage',
            chat_id=chat_id,
            text=text,
            reply_to_message_id=reply_to_message_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            **kwargs,
        )
        return response['result']

    async def send_photo(
        self,
        chat_id: ChatIdOrUsername,
        photo: PhotoInput,
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        show_caption_above_media: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a photo.

        ``photo`` may be a ``file_id``, an HTTP URL, an
        :class:`InputFile`, raw ``bytes``/``bytearray``, or a Pillow
        :class:`PIL.Image.Image` (converted to RGB and encoded as JPEG).

        See: https://core.telegram.org/bots/api#sendphoto
        """
        if not isinstance(photo, (str, InputFile)):
            photo = to_input_file(photo)

        response = await self.api_request(
            'sendPhoto',
            chat_id=chat_id,
            photo=photo,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            show_caption_above_media=show_caption_above_media,
            has_spoiler=has_spoiler,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_document(
        self,
        chat_id: ChatIdOrUsername,
        document: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        thumbnail: Optional[Union[str, InputFile]] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        disable_content_type_detection: Optional[bool] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a general file (document).

        ``document`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file.

        See: https://core.telegram.org/bots/api#senddocument
        """
        response = await self.api_request(
            'sendDocument',
            chat_id=chat_id,
            document=document,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            thumbnail=thumbnail,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            disable_content_type_detection=disable_content_type_detection,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_audio(
        self,
        chat_id: ChatIdOrUsername,
        audio: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        duration: Optional[int] = None,
        performer: Optional[str] = None,
        title: Optional[str] = None,
        thumbnail: Optional[Union[str, InputFile]] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send an audio file to be shown in the music player.

        ``audio`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file.

        See: https://core.telegram.org/bots/api#sendaudio
        """
        response = await self.api_request(
            'sendAudio',
            chat_id=chat_id,
            audio=audio,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            performer=performer,
            title=title,
            thumbnail=thumbnail,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_video(
        self,
        chat_id: ChatIdOrUsername,
        video: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        duration: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        thumbnail: Optional[Union[str, InputFile]] = None,
        cover: Optional[Union[str, InputFile]] = None,
        start_timestamp: Optional[int] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        show_caption_above_media: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
        supports_streaming: Optional[bool] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a video file.

        ``video`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file.

        See: https://core.telegram.org/bots/api#sendvideo
        """
        response = await self.api_request(
            'sendVideo',
            chat_id=chat_id,
            video=video,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            duration=duration,
            width=width,
            height=height,
            thumbnail=thumbnail,
            cover=cover,
            start_timestamp=start_timestamp,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            show_caption_above_media=show_caption_above_media,
            has_spoiler=has_spoiler,
            supports_streaming=supports_streaming,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_animation(
        self,
        chat_id: ChatIdOrUsername,
        animation: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        duration: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        thumbnail: Optional[Union[str, InputFile]] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        show_caption_above_media: Optional[bool] = None,
        has_spoiler: Optional[bool] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send an animation file (GIF or H.264/MPEG-4 AVC video).

        ``animation`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file.

        See: https://core.telegram.org/bots/api#sendanimation
        """
        response = await self.api_request(
            'sendAnimation',
            chat_id=chat_id,
            animation=animation,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            duration=duration,
            width=width,
            height=height,
            thumbnail=thumbnail,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            show_caption_above_media=show_caption_above_media,
            has_spoiler=has_spoiler,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_voice(
        self,
        chat_id: ChatIdOrUsername,
        voice: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        duration: Optional[int] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a voice note.

        ``voice`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file.

        See: https://core.telegram.org/bots/api#sendvoice
        """
        response = await self.api_request(
            'sendVoice',
            chat_id=chat_id,
            voice=voice,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            duration=duration,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_sticker(
        self,
        chat_id: ChatIdOrUsername,
        sticker: Union[str, InputFile],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        receiver_user_id: Optional[int] = None,
        callback_query_id: Optional[str] = None,
        emoji: Optional[str] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        suggested_post_parameters: Optional[SuggestedPostParametersDict] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, ForceReply, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a sticker.

        ``sticker`` may be a ``file_id``, an HTTP URL, or an
        :class:`InputFile` for uploading a local file. Animated and video
        stickers can't be sent via an HTTP URL.

        See: https://core.telegram.org/bots/api#sendsticker
        """
        response = await self.api_request(
            'sendSticker',
            chat_id=chat_id,
            sticker=sticker,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            receiver_user_id=receiver_user_id,
            callback_query_id=callback_query_id,
            emoji=emoji,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            suggested_post_parameters=suggested_post_parameters,
            reply_parameters=reply_parameters,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def send_media_group(
        self,
        chat_id: ChatIdOrUsername,
        media: list[Union[InputMedia, dict[str, Any]]],
        *,
        business_connection_id: Optional[str] = None,
        message_thread_id: Optional[int] = None,
        direct_messages_topic_id: Optional[int] = None,
        disable_notification: Optional[bool] = None,
        protect_content: Optional[bool] = None,
        allow_paid_broadcast: Optional[bool] = None,
        message_effect_id: Optional[str] = None,
        reply_parameters: Optional[ReplyParametersDict] = None,
        **kwargs: Any,
    ) -> list[dict[str, Any]]:
        """Send a group of photos, videos, documents or audios as an album.

        ``media`` is a list of 2-10 :class:`InputMedia` objects (or raw
        payload dictionaries) describing the messages to send.

        See: https://core.telegram.org/bots/api#sendmediagroup
        """
        response = await self.api_request(
            'sendMediaGroup',
            chat_id=chat_id,
            media=media,
            business_connection_id=business_connection_id,
            message_thread_id=message_thread_id,
            direct_messages_topic_id=direct_messages_topic_id,
            disable_notification=disable_notification,
            protect_content=protect_content,
            allow_paid_broadcast=allow_paid_broadcast,
            message_effect_id=message_effect_id,
            reply_parameters=reply_parameters,
            **kwargs,
        )
        return response['result']

    async def get_file(self, file_id: str) -> dict[str, Any]:
        """Return basic information about a file.

        See: https://core.telegram.org/bots/api#getfile
        """
        response = await self.api_request('getFile', file_id=file_id)
        return response['result']

    async def download_file(
        self,
        file_path: str,
        *,
        request_timeout: float = DEFAULT_REQUEST_TIMEOUT,
    ) -> bytes:
        """Download a file using the ``file_path`` returned by getFile.

        Args:
            file_path: The ``file_path`` value from a File object.
            request_timeout: HTTP timeout in seconds.

        Returns:
            The file contents as ``bytes``.

        Raises:
            TelegramError: If the download request fails.
        """
        url = self._file_url(file_path)
        status, data = await asyncio.to_thread(
            self._get, url, request_timeout
        )
        if status != 200:
            raise TelegramError(
                f'HTTP {status}: unable to download file',
                error_code=status,
            )
        return data

    async def send_chat_action(
        self,
        chat_id: ChatIdOrUsername,
        action: str,
        **kwargs: Any,
    ) -> bool:
        """Tell the user that something is happening on the bot's side.

        See: https://core.telegram.org/bots/api#sendchataction
        """
        response = await self.api_request(
            'sendChatAction',
            chat_id=chat_id,
            action=action,
            **kwargs,
        )
        return response['result']

    async def answer_callback_query(
        self,
        callback_query_id: str,
        *,
        text: Optional[str] = None,
        show_alert: Optional[bool] = None,
        url: Optional[str] = None,
        cache_time: Optional[int] = None,
    ) -> bool:
        """Answer a callback query.

        See: https://core.telegram.org/bots/api#answercallbackquery
        """
        response = await self.api_request(
            'answerCallbackQuery',
            callback_query_id=callback_query_id,
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )
        return response['result']

    async def answer_inline_query(
        self,
        inline_query_id: str,
        results: list[InlineQueryResult],
        *,
        cache_time: Optional[int] = None,
        is_personal: Optional[bool] = None,
        next_offset: Optional[str] = None,
        button: Optional[InlineQueryResultsButton] = None,
    ) -> bool:
        """Answer an inline query.

        See: https://core.telegram.org/bots/api#answerinlinequery
        """
        response = await self.api_request(
            'answerInlineQuery',
            inline_query_id=inline_query_id,
            results=results,
            cache_time=cache_time,
            is_personal=is_personal,
            next_offset=next_offset,
            button=button,
        )
        return response['result']

    async def approve_chat_join_request(
        self,
        chat_id: ChatIdOrUsername,
        user_id: int,
    ) -> bool:
        """Approve a chat join request.

        See: https://core.telegram.org/bots/api#approvechatjoinrequest
        """
        response = await self.api_request(
            'approveChatJoinRequest',
            chat_id=chat_id,
            user_id=user_id,
        )
        return response['result']

    async def decline_chat_join_request(
        self,
        chat_id: ChatIdOrUsername,
        user_id: int,
    ) -> bool:
        """Decline a chat join request.

        See: https://core.telegram.org/bots/api#declinechatjoinrequest
        """
        response = await self.api_request(
            'declineChatJoinRequest',
            chat_id=chat_id,
            user_id=user_id,
        )
        return response['result']

    async def edit_message_text(
        self,
        chat_id: ChatIdOrUsername,
        message_id: int,
        text: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Edit the text of a message.

        See: https://core.telegram.org/bots/api#editmessagetext
        """
        response = await self.api_request(
            'editMessageText',
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            **kwargs,
        )
        return response['result']

    async def edit_message_reply_markup(
        self,
        *,
        chat_id: Optional[ChatIdOrUsername] = None,
        message_id: Optional[int] = None,
        inline_message_id: Optional[str] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Edit only the reply markup of a message.

        Passing ``reply_markup=None`` removes the current inline keyboard.

        See: https://core.telegram.org/bots/api#editmessagereplymarkup
        """
        response = await self.api_request(
            'editMessageReplyMarkup',
            chat_id=chat_id,
            message_id=message_id,
            inline_message_id=inline_message_id,
            reply_markup=reply_markup,
        )
        return response['result']

    async def edit_message_caption(
        self,
        chat_id: ChatIdOrUsername,
        message_id: int,
        caption: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Edit the caption of a media message.

        See: https://core.telegram.org/bots/api#editmessagecaption
        """
        response = await self.api_request(
            'editMessageCaption',
            chat_id=chat_id,
            message_id=message_id,
            caption=caption,
            **kwargs,
        )
        return response['result']

    async def delete_message(self, chat_id: ChatIdOrUsername, message_id: int) -> bool:
        """Delete a message.

        See: https://core.telegram.org/bots/api#deletemessage
        """
        response = await self.api_request(
            'deleteMessage',
            chat_id=chat_id,
            message_id=message_id,
        )
        return response['result']

    async def set_message_reaction(
        self,
        chat_id: ChatIdOrUsername,
        message_id: int,
        reaction: Optional[list[ReactionType]] = None,
        *,
        is_big: Optional[bool] = None,
    ) -> bool:
        """Change the chosen reactions on a message.

        ``reaction`` is a list of reaction types, each of them either a raw
        payload dictionary or a :class:`VarnaReactionType` object (``emoji``,
        ``custom_emoji`` or ``paid``). Pass an empty list to remove all
        reactions from the message.

        See: https://core.telegram.org/bots/api#setmessagereaction
        """
        response = await self.api_request(
            'setMessageReaction',
            chat_id=chat_id,
            message_id=message_id,
            reaction=reaction,
            is_big=is_big,
        )
        return response['result']

    # ------------------------------------------------------------------ #
    # Chats and members                                                  #
    # ------------------------------------------------------------------ #

    async def get_chat(self, chat_id: ChatIdOrUsername) -> dict[str, Any]:
        """Return up-to-date information about a chat.

        Returns the raw ``ChatFullInfo`` payload.

        See: https://core.telegram.org/bots/api#getchat
        """
        response = await self.api_request('getChat', chat_id=chat_id)
        return response['result']

    async def create_chat_invite_link(
        self,
        chat_id: ChatIdOrUsername,
        *,
        name: Optional[str] = None,
        expire_date: Optional[int] = None,
        member_limit: Optional[int] = None,
        creates_join_request: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Create an additional invite link for a chat.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target channel in the format ``@channelusername``.
            name: Optional name for the invite link, 0-32 characters.
            expire_date: Optional Unix timestamp for when the link expires.
            member_limit: Optional maximum number of users that can be
                members of the chat simultaneously after joining via this
                link, 1-99999.
            creates_join_request: Pass ``True`` if users joining via this
                link need to be approved by chat administrators.

        See: https://core.telegram.org/bots/api#createchatinvitelink
        """
        response = await self.api_request(
            'createChatInviteLink',
            chat_id=chat_id,
            name=name,
            expire_date=expire_date,
            member_limit=member_limit,
            creates_join_request=creates_join_request,
        )
        return response['result']

    async def edit_chat_invite_link(
        self,
        chat_id: ChatIdOrUsername,
        invite_link: str,
        *,
        name: Optional[str] = None,
        expire_date: Optional[int] = None,
        member_limit: Optional[int] = None,
        creates_join_request: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Edit a non-primary invite link created by the bot.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target channel in the format ``@channelusername``.
            invite_link: The invite link to edit.
            name: Optional new name for the invite link, 0-32 characters.
            expire_date: Optional Unix timestamp for when the link expires.
            member_limit: Optional maximum number of users that can be
                members of the chat simultaneously after joining via this
                link, 1-99999.
            creates_join_request: Pass ``True`` if users joining via this
                link need to be approved by chat administrators.

        See: https://core.telegram.org/bots/api#editchatinvitelink
        """
        response = await self.api_request(
            'editChatInviteLink',
            chat_id=chat_id,
            invite_link=invite_link,
            name=name,
            expire_date=expire_date,
            member_limit=member_limit,
            creates_join_request=creates_join_request,
        )
        return response['result']

    async def revoke_chat_invite_link(
        self,
        chat_id: ChatIdOrUsername,
        invite_link: str,
    ) -> dict[str, Any]:
        """Revoke an invite link created by the bot.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target channel in the format ``@channelusername``.
            invite_link: The invite link to revoke.

        See: https://core.telegram.org/bots/api#revokechatinvitelink
        """
        response = await self.api_request(
            'revokeChatInviteLink',
            chat_id=chat_id,
            invite_link=invite_link,
        )
        return response['result']

    async def get_chat_administrators(
        self,
        chat_id: ChatIdOrUsername,
        *,
        return_bots: Optional[bool] = None,
    ) -> list[dict[str, Any]]:
        """Return a list of administrators in a chat.

        Args:
            chat_id: Unique identifier for the target chat or username of
                the target supergroup or channel in the format ``@username``.
            return_bots: Pass ``True`` to additionally receive all bots that
                are administrators of the chat. By default, bots other than
                the current bot are omitted.

        See: https://core.telegram.org/bots/api#getchatadministrators
        """
        response = await self.api_request(
            'getChatAdministrators',
            chat_id=chat_id,
            return_bots=return_bots,
        )
        return response['result']

    async def get_chat_member_count(self, chat_id: ChatIdOrUsername) -> int:
        """Return the number of members in a chat.

        See: https://core.telegram.org/bots/api#getchatmembercount
        """
        response = await self.api_request(
            'getChatMemberCount',
            chat_id=chat_id,
        )
        return response['result']

    async def get_chat_member(
        self,
        chat_id: ChatIdOrUsername,
        user_id: int,
    ) -> dict[str, Any]:
        """Return information about a member of a chat.

        See: https://core.telegram.org/bots/api#getchatmember
        """
        response = await self.api_request(
            'getChatMember',
            chat_id=chat_id,
            user_id=user_id,
        )
        return response['result']

    async def get_user_personal_chat_messages(
        self,
        user_id: int,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Return the last messages from a user's personal chat.

        Args:
            user_id: Unique identifier for the target user.
            limit: The maximum number of messages to return; 1-20.

        See: https://core.telegram.org/bots/api#getuserpersonalchatmessages
        """
        response = await self.api_request(
            'getUserPersonalChatMessages',
            user_id=user_id,
            limit=limit,
        )
        return response['result']

    # ------------------------------------------------------------------ #
    # Ephemeral messages                                                  #
    # ------------------------------------------------------------------ #

    async def edit_ephemeral_message_text(
        self,
        chat_id: ChatIdOrUsername,
        receiver_user_id: int,
        ephemeral_message_id: int,
        text: str,
        *,
        parse_mode: Optional[str] = None,
        entities: Optional[list[MessageEntityDict]] = None,
        link_preview_options: Optional[dict[str, Any]] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> bool:
        """Edit the text of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagetext
        """
        response = await self.api_request(
            'editEphemeralMessageText',
            chat_id=chat_id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=ephemeral_message_id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            link_preview_options=link_preview_options,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def edit_ephemeral_message_media(
        self,
        chat_id: ChatIdOrUsername,
        receiver_user_id: int,
        ephemeral_message_id: int,
        media: Any,
        *,
        reply_markup: Optional[Union[InlineKeyboardMarkup, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> bool:
        """Edit the media of an ephemeral message.

        ``media`` must be an ``InputMedia`` object (any object exposing a
        ``to_dict`` method, or a raw dictionary). A new file can't be
        uploaded; use a previously uploaded ``file_id`` or a URL.

        See: https://core.telegram.org/bots/api#editephemeralmessagemedia
        """
        response = await self.api_request(
            'editEphemeralMessageMedia',
            chat_id=chat_id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=ephemeral_message_id,
            media=media,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def edit_ephemeral_message_caption(
        self,
        chat_id: ChatIdOrUsername,
        receiver_user_id: int,
        ephemeral_message_id: int,
        *,
        caption: Optional[str] = None,
        parse_mode: Optional[str] = None,
        caption_entities: Optional[list[MessageEntityDict]] = None,
        reply_markup: Optional[Union[InlineKeyboardMarkup, dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> bool:
        """Edit the caption of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagecaption
        """
        response = await self.api_request(
            'editEphemeralMessageCaption',
            chat_id=chat_id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=ephemeral_message_id,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            reply_markup=reply_markup,
            **kwargs,
        )
        return response['result']

    async def edit_ephemeral_message_reply_markup(
        self,
        chat_id: ChatIdOrUsername,
        receiver_user_id: int,
        ephemeral_message_id: int,
        *,
        reply_markup: Optional[Union[InlineKeyboardMarkup, dict[str, Any]]] = None,
    ) -> bool:
        """Edit only the reply markup of an ephemeral message.

        See: https://core.telegram.org/bots/api#editephemeralmessagereplymarkup
        """
        response = await self.api_request(
            'editEphemeralMessageReplyMarkup',
            chat_id=chat_id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=ephemeral_message_id,
            reply_markup=reply_markup,
        )
        return response['result']

    async def delete_ephemeral_message(
        self,
        chat_id: ChatIdOrUsername,
        receiver_user_id: int,
        ephemeral_message_id: int,
    ) -> bool:
        """Delete an ephemeral message.

        See: https://core.telegram.org/bots/api#deleteephemeralmessage
        """
        response = await self.api_request(
            'deleteEphemeralMessage',
            chat_id=chat_id,
            receiver_user_id=receiver_user_id,
            ephemeral_message_id=ephemeral_message_id,
        )
        return response['result']

    async def get_me(self) -> dict[str, Any]:
        """Return information about the bot itself.

        See: https://core.telegram.org/bots/api#getme
        """
        response = await self.api_request('getMe')
        return response['result']

    async def set_my_settings(
        self,
        *,
        supports_inline_queries: Optional[bool] = None,
        inline_query_placeholder: Optional[str] = None,
        needs_inline_query_location: Optional[bool] = None,
        inline_feedback_share_denominator: Optional[int] = None,
        can_join_groups: Optional[bool] = None,
        can_read_all_group_messages: Optional[bool] = None,
        can_connect_to_business: Optional[bool] = None,
        can_manage_bots: Optional[bool] = None,
        supports_guest_queries: Optional[bool] = None,
        supports_join_request_queries: Optional[bool] = None,
        has_topics_enabled: Optional[bool] = None,
        allows_users_to_create_topics: Optional[bool] = None,
        has_topic_sidebar: Optional[bool] = None,
        can_communicate_with_bots: Optional[bool] = None,
        callback_query_mode: Optional[str] = None,
    ) -> bool:
        """Change the settings of the bot.

        Settings that aren't specified remain unchanged.

        See: https://core.telegram.org/bots/api#setmysettings
        """
        response = await self.api_request(
            'setMySettings',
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
        return response['result']

    async def set_my_commands(
        self,
        commands: list[VarnaBotCommand],
        *,
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
    ) -> bool:
        """Change the list of the bot's commands.

        Args:
            commands: List of :class:`VarnaBotCommand` objects (or any
                object with a ``to_dict`` method).
            scope: Optional :class:`VarnaBotCommandScope`. Defaults to
                :meth:`VarnaBotCommandScope.default` (everyone).
            language_code: Optional two-letter ISO 639-1 language code.

        See: https://core.telegram.org/bots/api#setmycommands
        """
        response = await self.api_request(
            'setMyCommands',
            commands=commands,
            scope=scope,
            language_code=language_code,
        )
        return response['result']

    async def delete_my_commands(
        self,
        *,
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
    ) -> bool:
        """Delete the bot's commands for a scope and language.

        See: https://core.telegram.org/bots/api#deletemycommands
        """
        response = await self.api_request(
            'deleteMyCommands',
            scope=scope,
            language_code=language_code,
        )
        return response['result']

    async def get_my_commands(
        self,
        *,
        scope: Optional[VarnaBotCommandScope] = None,
        language_code: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Return the bot's commands for a scope and language.

        See: https://core.telegram.org/bots/api#getmycommands
        """
        response = await self.api_request(
            'getMyCommands',
            scope=scope,
            language_code=language_code,
        )
        return response['result']

    async def set_my_name(
        self,
        *,
        name: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> bool:
        """Change the bot's name.

        See: https://core.telegram.org/bots/api#setmyname
        """
        response = await self.api_request(
            'setMyName',
            name=name,
            language_code=language_code,
        )
        return response['result']

    async def get_my_name(
        self,
        *,
        language_code: Optional[str] = None,
    ) -> dict[str, Any]:
        """Return the current bot name for a language.

        See: https://core.telegram.org/bots/api#getmyname
        """
        response = await self.api_request(
            'getMyName',
            language_code=language_code,
        )
        return response['result']

    async def set_my_description(
        self,
        *,
        description: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> bool:
        """Change the bot's description.

        See: https://core.telegram.org/bots/api#setmydescription
        """
        response = await self.api_request(
            'setMyDescription',
            description=description,
            language_code=language_code,
        )
        return response['result']

    async def get_my_description(
        self,
        *,
        language_code: Optional[str] = None,
    ) -> dict[str, Any]:
        """Return the current bot description for a language.

        See: https://core.telegram.org/bots/api#getmydescription
        """
        response = await self.api_request(
            'getMyDescription',
            language_code=language_code,
        )
        return response['result']

    async def set_my_short_description(
        self,
        *,
        short_description: Optional[str] = None,
        language_code: Optional[str] = None,
    ) -> bool:
        """Change the bot's short description.

        See: https://core.telegram.org/bots/api#setmyshortdescription
        """
        response = await self.api_request(
            'setMyShortDescription',
            short_description=short_description,
            language_code=language_code,
        )
        return response['result']

    async def get_my_short_description(
        self,
        *,
        language_code: Optional[str] = None,
    ) -> dict[str, Any]:
        """Return the current bot short description for a language.

        See: https://core.telegram.org/bots/api#getmyshortdescription
        """
        response = await self.api_request(
            'getMyShortDescription',
            language_code=language_code,
        )
        return response['result']

    async def set_my_profile_photo(
        self,
        photo: InputProfilePhoto,
    ) -> bool:
        """Change the bot's profile photo.

        Args:
            photo: An :class:`InputProfilePhoto` describing the new photo.
                Profile photos can only be uploaded as new files, so the
                underlying media must be a local :class:`InputFile`.

        See: https://core.telegram.org/bots/api#setmyprofilephoto
        """
        response = await self.api_request(
            'setMyProfilePhoto',
            photo=photo,
        )
        return response['result']

    async def remove_my_profile_photo(self) -> bool:
        """Remove the bot's profile photo.

        See: https://core.telegram.org/bots/api#removemyprofilephoto
        """
        response = await self.api_request('removeMyProfilePhoto')
        return response['result']

    async def get_updates(
        self,
        *,
        offset: Optional[int] = None,
        limit: Optional[int] = None,
        timeout: Optional[int] = None,
        allowed_updates: Optional[list[str]] = None,
    ) -> list[dict[str, Any]]:
        """Receive incoming updates using long polling.

        To discard updates queued before polling starts, call with
        ``offset=-1`` (optionally ``limit=1`` and ``timeout=0``) and use the
        returned ``update_id + 1`` as the next offset.

        See: https://core.telegram.org/bots/api#getupdates
        """
        request_timeout = DEFAULT_REQUEST_TIMEOUT
        if timeout is not None:
            request_timeout = max(DEFAULT_REQUEST_TIMEOUT, timeout + 30.0)

        response = await self.api_request(
            'getUpdates',
            request_timeout=request_timeout,
            offset=offset,
            limit=limit,
            timeout=timeout,
            allowed_updates=allowed_updates,
        )
        return response['result']

    # ------------------------------------------------------------------ #
    # Sticker sets                                                        #
    # ------------------------------------------------------------------ #

    async def get_sticker_set(self, name: str) -> dict[str, Any]:
        """Return a sticker set.

        See: https://core.telegram.org/bots/api#getstickerset
        """
        response = await self.api_request('getStickerSet', name=name)
        return response['result']

    async def get_custom_emoji_stickers(
        self,
        custom_emoji_ids: list[str],
    ) -> list[dict[str, Any]]:
        """Return custom emoji stickers by their identifiers.

        See: https://core.telegram.org/bots/api#getcustomemojistickers
        """
        response = await self.api_request(
            'getCustomEmojiStickers',
            custom_emoji_ids=custom_emoji_ids,
        )
        return response['result']

    async def upload_sticker_file(
        self,
        user_id: int,
        sticker: InputFile,
        sticker_format: str,
    ) -> dict[str, Any]:
        """Upload a sticker file for later use in a sticker set.

        See: https://core.telegram.org/bots/api#uploadstickerfile
        """
        response = await self.api_request(
            'uploadStickerFile',
            user_id=user_id,
            sticker=sticker,
            sticker_format=sticker_format,
        )
        return response['result']

    async def create_new_sticker_set(
        self,
        user_id: int,
        name: str,
        title: str,
        stickers: list[VarnaInputSticker],
        *,
        sticker_type: Optional[str] = None,
        needs_repainting: Optional[bool] = None,
    ) -> bool:
        """Create a new sticker set owned by a user.

        See: https://core.telegram.org/bots/api#createnewstickerset
        """
        response = await self.api_request(
            'createNewStickerSet',
            user_id=user_id,
            name=name,
            title=title,
            stickers=stickers,
            sticker_type=sticker_type,
            needs_repainting=needs_repainting,
        )
        return response['result']

    async def add_sticker_to_set(
        self,
        user_id: int,
        name: str,
        sticker: VarnaInputSticker,
    ) -> bool:
        """Add a new sticker to a set created by the bot.

        See: https://core.telegram.org/bots/api#addstickertoset
        """
        response = await self.api_request(
            'addStickerToSet',
            user_id=user_id,
            name=name,
            sticker=sticker,
        )
        return response['result']

    async def set_sticker_position_in_set(
        self,
        sticker: str,
        position: int,
    ) -> bool:
        """Move a sticker in a set created by the bot to a position.

        See: https://core.telegram.org/bots/api#setstickerpositioninset
        """
        response = await self.api_request(
            'setStickerPositionInSet',
            sticker=sticker,
            position=position,
        )
        return response['result']

    async def delete_sticker_from_set(self, sticker: str) -> bool:
        """Delete a sticker from a set created by the bot.

        See: https://core.telegram.org/bots/api#deletestickerfromset
        """
        response = await self.api_request(
            'deleteStickerFromSet',
            sticker=sticker,
        )
        return response['result']

    async def replace_sticker_in_set(
        self,
        user_id: int,
        name: str,
        old_sticker: str,
        sticker: VarnaInputSticker,
    ) -> bool:
        """Replace an existing sticker in a sticker set with a new one.

        See: https://core.telegram.org/bots/api#replacestickerinset
        """
        response = await self.api_request(
            'replaceStickerInSet',
            user_id=user_id,
            name=name,
            old_sticker=old_sticker,
            sticker=sticker,
        )
        return response['result']

    async def set_sticker_emoji_list(
        self,
        sticker: str,
        emoji_list: list[str],
    ) -> bool:
        """Change the list of emoji assigned to a sticker.

        See: https://core.telegram.org/bots/api#setstickeremojilist
        """
        response = await self.api_request(
            'setStickerEmojiList',
            sticker=sticker,
            emoji_list=emoji_list,
        )
        return response['result']

    async def set_sticker_keywords(
        self,
        sticker: str,
        *,
        keywords: Optional[list[str]] = None,
    ) -> bool:
        """Change search keywords assigned to a sticker.

        See: https://core.telegram.org/bots/api#setstickerkeywords
        """
        response = await self.api_request(
            'setStickerKeywords',
            sticker=sticker,
            keywords=keywords,
        )
        return response['result']

    async def set_sticker_mask_position(
        self,
        sticker: str,
        *,
        mask_position: Optional[VarnaMaskPosition] = None,
    ) -> bool:
        """Change the mask position of a mask sticker.

        See: https://core.telegram.org/bots/api#setstickermaskposition
        """
        response = await self.api_request(
            'setStickerMaskPosition',
            sticker=sticker,
            mask_position=mask_position,
        )
        return response['result']

    async def set_sticker_set_title(
        self,
        name: str,
        title: str,
    ) -> bool:
        """Set the title of a created sticker set.

        See: https://core.telegram.org/bots/api#setstickersettitle
        """
        response = await self.api_request(
            'setStickerSetTitle',
            name=name,
            title=title,
        )
        return response['result']

    async def set_sticker_set_thumbnail(
        self,
        name: str,
        user_id: int,
        thumbnail: Union[str, InputFile],
        format: str,
    ) -> bool:
        """Set the thumbnail of a regular or mask sticker set.

        See: https://core.telegram.org/bots/api#setstickersetthumbnail
        """
        response = await self.api_request(
            'setStickerSetThumbnail',
            name=name,
            user_id=user_id,
            thumbnail=thumbnail,
            format=format,
        )
        return response['result']

    async def set_custom_emoji_sticker_set_thumbnail(
        self,
        name: str,
        *,
        custom_emoji_id: Optional[str] = None,
    ) -> bool:
        """Set the thumbnail of a custom emoji sticker set.

        See: https://core.telegram.org/bots/api#setcustomemojistickersetthumbnail
        """
        response = await self.api_request(
            'setCustomEmojiStickerSetThumbnail',
            name=name,
            custom_emoji_id=custom_emoji_id,
        )
        return response['result']

    async def delete_sticker_set(self, name: str) -> bool:
        """Delete a sticker set that was created by the bot.

        See: https://core.telegram.org/bots/api#deletestickerset
        """
        response = await self.api_request(
            'deleteStickerSet',
            name=name,
        )
        return response['result']
