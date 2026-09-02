"""Telegram chat join request model.

See: https://core.telegram.org/bots/api#chatjoinrequest
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .chat import VarnaChat
from .user import VarnaUser


class VarnaChatJoinRequest(VarnaObject):
    """Represents a join request sent to a chat."""

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.chat: VarnaChat = VarnaChat(data['chat'])
        self.from_user: VarnaUser = VarnaUser(data['from'], bot=bot)
        self.user_chat_id: int = data['user_chat_id']
        self.date: int = data['date']

        # Optional fields.
        self.bio: Optional[str] = data.get('bio')
        self.invite_link: Optional[dict[str, Any]] = data.get('invite_link')

        # Object used to approve or decline the request.
        self.bot: Optional[BotLike] = bot

    async def approve(self) -> bool:
        """Approve this chat join request.

        See: https://core.telegram.org/bots/api#approvechatjoinrequest

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this chat join request has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot approve: this VarnaChatJoinRequest has no bot attached'
            )

        return await self.bot.approve_chat_join_request(
            self.chat,
            self.from_user,
        )

    async def decline(self) -> bool:
        """Decline this chat join request.

        See: https://core.telegram.org/bots/api#declinechatjoinrequest

        Returns:
            ``True`` on success.

        Raises:
            RuntimeError: If this chat join request has no bot attached.
        """
        if self.bot is None:
            raise RuntimeError(
                'cannot decline: this VarnaChatJoinRequest has no bot attached'
            )

        return await self.bot.decline_chat_join_request(
            self.chat,
            self.from_user,
        )
