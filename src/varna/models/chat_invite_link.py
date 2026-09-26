"""Telegram chat invite link model.

See: https://core.telegram.org/bots/api#chatinvitelink
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .user import VarnaUser


class VarnaChatInviteLink(VarnaObject):
    """Represents an invite link for a chat."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.invite_link: str = data['invite_link']
        self.creator: VarnaUser = VarnaUser(data['creator'], bot=bot)
        self.creates_join_request: bool = data['creates_join_request']
        self.is_primary: bool = data['is_primary']
        self.is_revoked: bool = data['is_revoked']

        # Optional fields.
        self.name: Optional[str] = data.get('name')
        self.expire_date: Optional[int] = data.get('expire_date')
        self.member_limit: Optional[int] = data.get('member_limit')
        self.pending_join_request_count: Optional[int] = data.get(
            'pending_join_request_count'
        )
        self.subscription_period: Optional[int] = data.get(
            'subscription_period'
        )
        self.subscription_price: Optional[int] = data.get(
            'subscription_price'
        )
        self.description: Optional[str] = data.get('description')

        # Object used to perform follow-up operations on the link.
        self.bot: Optional[BotLike] = bot
