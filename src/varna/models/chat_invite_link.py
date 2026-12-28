"""Telegram chat invite link model.

See: https://core.telegram.org/bots/api#chatinvitelink
"""

from typing import Any

from varna._protocols import BotLike

from .base import VarnaObject
from .user import VarnaUser


class VarnaChatInviteLink(VarnaObject):
    """Represents an invite link for a chat."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.invite_link: str = data['invite_link']
        self.creator: VarnaUser = VarnaUser(data['creator'], bot=bot)
        self.creates_join_request: bool = data['creates_join_request']
        self.is_primary: bool = data['is_primary']
        self.is_revoked: bool = data['is_revoked']

        # Optional fields.
        self.name: str | None = data.get('name')
        self.expire_date: int | None = data.get('expire_date')
        self.member_limit: int | None = data.get('member_limit')
        self.pending_join_request_count: int | None = data.get(
            'pending_join_request_count'
        )
        self.subscription_period: int | None = data.get('subscription_period')
        self.subscription_price: int | None = data.get('subscription_price')
        self.description: str | None = data.get('description')

        # Object used to perform follow-up operations on the link.
        self.bot: BotLike | None = bot
