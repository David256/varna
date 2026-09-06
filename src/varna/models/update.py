"""Telegram update model.

See: https://core.telegram.org/bots/api#update
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .callback_query import VarnaCallbackQuery
from .chat_join_request import VarnaChatJoinRequest
from .chosen_inline_result import VarnaChosenInlineResult
from .inline_query import VarnaInlineQuery
from .message import VarnaMessage


class VarnaUpdate(VarnaObject):
    """Represents an incoming update."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required field.
        self.update_id: int = data['update_id']

        self.bot: Optional[BotLike] = bot
        self.message: Optional[VarnaMessage] = self._build_message('message')
        self.edited_message: Optional[VarnaMessage] = self._build_message(
            'edited_message'
        )
        self.channel_post: Optional[VarnaMessage] = self._build_message(
            'channel_post'
        )
        self.edited_channel_post: Optional[VarnaMessage] = self._build_message(
            'edited_channel_post'
        )
        self.callback_query: Optional[VarnaCallbackQuery] = self._build_callback_query()
        self.inline_query: Optional[VarnaInlineQuery] = self._build_inline_query()
        self.chosen_inline_result: Optional[VarnaChosenInlineResult] = (
            self._build_chosen_inline_result()
        )
        self.chat_join_request: Optional[VarnaChatJoinRequest] = (
            self._build_chat_join_request()
        )

    def _build_message(self, key: str) -> Optional[VarnaMessage]:
        payload = self._raw.get(key)
        if payload is None:
            return None
        return VarnaMessage(payload, bot=self.bot)

    def _build_callback_query(self) -> Optional[VarnaCallbackQuery]:
        payload = self._raw.get('callback_query')
        if payload is None:
            return None
        return VarnaCallbackQuery(payload, bot=self.bot)

    def _build_inline_query(self) -> Optional[VarnaInlineQuery]:
        payload = self._raw.get('inline_query')
        if payload is None:
            return None
        return VarnaInlineQuery(payload, bot=self.bot)

    def _build_chosen_inline_result(self) -> Optional[VarnaChosenInlineResult]:
        payload = self._raw.get('chosen_inline_result')
        if payload is None:
            return None
        return VarnaChosenInlineResult(payload, bot=self.bot)

    def _build_chat_join_request(self) -> Optional[VarnaChatJoinRequest]:
        payload = self._raw.get('chat_join_request')
        if payload is None:
            return None
        return VarnaChatJoinRequest(payload, bot=self.bot)

    def messages(self) -> list[VarnaMessage]:
        """Return every message carried by this update."""
        return [
            message
            for message in (
                self.message,
                self.edited_message,
                self.channel_post,
                self.edited_channel_post,
            )
            if message is not None
        ]
