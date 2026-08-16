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
from typing import Any, Optional
from urllib.parse import urlparse

DEFAULT_BASE_URL = 'https://api.telegram.org'
DEFAULT_REQUEST_TIMEOUT = 60.0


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

    def _post(self, url: str, body: bytes, timeout: float) -> tuple[int, str]:
        """Perform a blocking HTTPS POST request.

        Returns:
            A ``(status_code, response_text)`` tuple.
        """
        parsed = urlparse(url)
        connection = http.client.HTTPSConnection(
            parsed.hostname or '',
            parsed.port or 443,
            timeout=timeout,
        )
        try:
            connection.request(
                'POST',
                parsed.path,
                body=body,
                headers={
                    'Content-Type': 'application/json',
                    'Connection': 'close',
                },
            )
            response = connection.getresponse()
            return response.status, response.read().decode('utf-8')
        finally:
            connection.close()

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
            key: _to_jsonable(value)
            for key, value in params.items()
            if value is not None
        }
        body = json.dumps(filtered).encode('utf-8')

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
        chat_id: int,
        text: str,
        *,
        reply_to_message_id: Optional[int] = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Send a text message.

        See: https://core.telegram.org/bots/api#sendmessage
        """
        response = await self.api_request(
            'sendMessage',
            chat_id=chat_id,
            text=text,
            reply_to_message_id=reply_to_message_id,
            **kwargs,
        )
        return response['result']

    async def send_chat_action(
        self,
        chat_id: int,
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
        results: list[Any],
        *,
        cache_time: Optional[int] = None,
        is_personal: Optional[bool] = None,
        next_offset: Optional[str] = None,
        button: Optional[Any] = None,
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
        chat_id: int,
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
        chat_id: int,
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
        chat_id: int,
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
        chat_id: Optional[int] = None,
        message_id: Optional[int] = None,
        inline_message_id: Optional[str] = None,
        reply_markup: Optional[Any] = None,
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
        chat_id: int,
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

    async def delete_message(self, chat_id: int, message_id: int) -> bool:
        """Delete a message.

        See: https://core.telegram.org/bots/api#deletemessage
        """
        response = await self.api_request(
            'deleteMessage',
            chat_id=chat_id,
            message_id=message_id,
        )
        return response['result']

    async def get_me(self) -> dict[str, Any]:
        """Return information about the bot itself.

        See: https://core.telegram.org/bots/api#getme
        """
        response = await self.api_request('getMe')
        return response['result']

    async def get_updates(
        self,
        *,
        offset: Optional[int] = None,
        limit: Optional[int] = None,
        timeout: Optional[int] = None,
        allowed_updates: Optional[list[str]] = None,
        drop_pending_updates: Optional[bool] = None,
    ) -> list[dict[str, Any]]:
        """Receive incoming updates using long polling.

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
            drop_pending_updates=drop_pending_updates,
        )
        return response['result']
