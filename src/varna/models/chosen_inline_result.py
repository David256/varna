"""Telegram chosen inline result model.

See: https://core.telegram.org/bots/api#choseninlineresult
"""

from __future__ import annotations

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .user import VarnaUser


class VarnaChosenInlineResult(VarnaObject):
    """Represents an inline query result chosen by the user.

    When a user taps an inline result and it is sent to their chat partner,
    Telegram delivers a ``chosen_inline_result`` update instead of a message.
    This object models that update. There is no method to answer it; it is a
    notification only.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.result_id: str = data['result_id']
        self.from_user: VarnaUser = VarnaUser(data['from'], bot=bot)
        self.query: str = data['query']

        # Optional fields.
        self.location: Optional[dict[str, Any]] = data.get('location')
        self.inline_message_id: Optional[str] = data.get('inline_message_id')

        # Object used to act on the sent inline message (for example via
        # ``inline_message_id``). It must provide the high-level methods
        # defined by ``BotLike``.
        self.bot: Optional[BotLike] = bot
