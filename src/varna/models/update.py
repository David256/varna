"""Telegram update model.

See: https://core.telegram.org/bots/api#update
"""

from typing import Any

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
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Required field.
        self.update_id: int = data['update_id']

        self.bot: BotLike | None = bot
        self.message: VarnaMessage | None = self._build_message('message')
        self.edited_message: VarnaMessage | None = self._build_message(
            'edited_message'
        )
        self.channel_post: VarnaMessage | None = self._build_message(
            'channel_post'
        )
        self.edited_channel_post: VarnaMessage | None = self._build_message(
            'edited_channel_post'
        )
        self.callback_query: VarnaCallbackQuery | None = (
            self._build_callback_query()
        )
        self.inline_query: VarnaInlineQuery | None = self._build_inline_query()
        self.chosen_inline_result: VarnaChosenInlineResult | None = (
            self._build_chosen_inline_result()
        )
        self.chat_join_request: VarnaChatJoinRequest | None = (
            self._build_chat_join_request()
        )

    def _build_message(self, key: str) -> VarnaMessage | None:
        payload = self._raw.get(key)
        if payload is None:
            return None
        return VarnaMessage(payload, bot=self.bot)

    def _build_callback_query(self) -> VarnaCallbackQuery | None:
        payload = self._raw.get('callback_query')
        if payload is None:
            return None
        return VarnaCallbackQuery(payload, bot=self.bot)

    def _build_inline_query(self) -> VarnaInlineQuery | None:
        payload = self._raw.get('inline_query')
        if payload is None:
            return None
        return VarnaInlineQuery(payload, bot=self.bot)

    def _build_chosen_inline_result(self) -> VarnaChosenInlineResult | None:
        payload = self._raw.get('chosen_inline_result')
        if payload is None:
            return None
        return VarnaChosenInlineResult(payload, bot=self.bot)

    def _build_chat_join_request(self) -> VarnaChatJoinRequest | None:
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
