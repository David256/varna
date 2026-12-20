"""Telegram BotFullInfo model.

See: https://core.telegram.org/bots/api#botfullinfo
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .user import VarnaUser


class VarnaBotFullInfo(VarnaUser):
    """Represents full information about the bot itself.

    The ``getMe`` method returns a ``BotFullInfo`` object, which extends the
    regular :class:`VarnaUser` with the fields that are only returned for the
    bot's own profile.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data, bot=bot)

        # Fields specific to BotFullInfo.
        self.active_usernames: Optional[list[str]] = data.get(
            'active_usernames'
        )
        self.can_join_groups: Optional[bool] = data.get('can_join_groups')
        self.can_read_all_group_messages: Optional[bool] = data.get(
            'can_read_all_group_messages'
        )
        self.supports_guest_queries: Optional[bool] = data.get(
            'supports_guest_queries'
        )
        self.supports_inline_queries: Optional[bool] = data.get(
            'supports_inline_queries'
        )
        self.inline_query_placeholder: Optional[str] = data.get(
            'inline_query_placeholder'
        )
        self.needs_inline_query_location: Optional[bool] = data.get(
            'needs_inline_query_location'
        )
        self.can_connect_to_business: Optional[bool] = data.get(
            'can_connect_to_business'
        )
        self.has_main_web_app: Optional[bool] = data.get('has_main_web_app')
        self.has_topics_enabled: Optional[bool] = data.get(
            'has_topics_enabled'
        )
        self.allows_users_to_create_topics: Optional[bool] = data.get(
            'allows_users_to_create_topics'
        )
        self.has_topic_sidebar: Optional[bool] = data.get(
            'has_topic_sidebar'
        )
        self.can_manage_bots: Optional[bool] = data.get('can_manage_bots')
        self.supports_join_request_queries: Optional[bool] = data.get(
            'supports_join_request_queries'
        )
