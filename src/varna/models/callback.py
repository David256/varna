"""Telegram callback query model.

See: https://core.telegram.org/bots/api#callbackquery
"""

from typing import Any, Optional

from varna.client import VarnaClient

from .base import VarnaObject
from .message import VarnaMessage
from .user import VarnaUser


class VarnaCallback(VarnaObject):
    """Represents a callback query from an inline keyboard button."""

    def __init__(
        self,
        data: dict[str, Any],
        client: Optional[VarnaClient] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.id: str = data['id']
        self.from_user: VarnaUser = VarnaUser(data['from'])
        self.chat_instance: str = data['chat_instance']

        # Optional fields.
        self.data: Optional[str] = data.get('data')
        self.inline_message_id: Optional[str] = data.get('inline_message_id')
        self.game_short_name: Optional[str] = data.get('game_short_name')
        self.message: Optional[VarnaMessage] = (
            VarnaMessage(data['message'], client=client)
            if 'message' in data
            else None
        )

        # Object used to answer the callback; it must provide an async
        # ``answer_callback_query(...)`` method.
        self.client: Optional[VarnaClient] = client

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
        if self.client is None:
            raise RuntimeError(
                'cannot answer: this VarnaCallback has no client attached'
            )

        return await self.client.answer_callback_query(
            callback_query_id=self.id,
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )
