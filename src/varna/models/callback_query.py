"""Telegram callback query model.

See: https://core.telegram.org/bots/api#callbackquery
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .message import VarnaMessage
from .user import VarnaUser


class VarnaCallbackQuery(VarnaObject):
    """Represents a callback query from an inline keyboard button."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.id: str = data['id']
        self.from_user: VarnaUser = VarnaUser(data['from'], bot=bot)
        self.chat_instance: str = data['chat_instance']

        # Optional fields.
        self.data: Optional[str] = data.get('data')
        self.inline_message_id: Optional[str] = data.get('inline_message_id')
        self.game_short_name: Optional[str] = data.get('game_short_name')
        self.message: Optional[VarnaMessage] = (
            VarnaMessage(data['message'], bot=bot)
            if 'message' in data
            else None
        )

        # Object used to answer the callback query; it must provide an
        # async ``answer_callback_query(...)`` method.
        self.bot: Optional[BotLike] = bot

    async def answer(
        self,
        text: Optional[str] = None,
        *,
        show_alert: bool = False,
        url: Optional[str] = None,
        cache_time: Optional[int] = None,
    ) -> bool:
        """Answer this callback query.

        See: https://core.telegram.org/bots/api#answercallbackquery
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot answer: this VarnaCallbackQuery has no bot attached'
            )

        return await self.bot.answer_callback_query(
            callback_query_id=self.id,
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )

    async def show_notification(self, text: str) -> bool:
        """Answer the callback query with a non-intrusive notification."""
        return await self.answer(text, show_alert=False)

    async def show_popup(self, text: str) -> bool:
        """Answer the callback query with an alert popup."""
        return await self.answer(text, show_alert=True)

    async def open_url(self, url: str) -> bool:
        """Answer the callback query by opening ``url`` for the user."""
        return await self.answer(url=url)

    async def remove(self) -> bool:
        """Remove the inline keyboard from this callback query's message.

        Returns:
            ``True`` when the reply markup was removed.

        Raises:
            RuntimeError: If there is no message to edit and no inline
                message id, or if the callback query has no bot attached.
        """
        if self.message is not None:
            await self.message.edit_reply_markup()
            return True

        if self.inline_message_id is not None:
            if self.bot is None:
                raise RuntimeError(
                    'cannot remove buttons: this VarnaCallbackQuery has no bot attached'
                )
            await self.bot.edit_message_reply_markup(
                inline_message_id=self.inline_message_id,
                reply_markup=None,
            )
            return True

        raise RuntimeError(
            'cannot remove buttons: this callback query has no message or inline_message_id'
        )
