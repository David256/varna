"""Telegram BotFullInfo model.

See: https://core.telegram.org/bots/api#botfullinfo
"""

from typing import Any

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
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data, bot=bot)

        # Fields specific to BotFullInfo.
        self.active_usernames: list[str] | None = data.get('active_usernames')
        self.can_join_groups: bool | None = data.get('can_join_groups')
        self.can_read_all_group_messages: bool | None = data.get(
            'can_read_all_group_messages'
        )
        self.supports_guest_queries: bool | None = data.get(
            'supports_guest_queries'
        )
        self.supports_inline_queries: bool | None = data.get(
            'supports_inline_queries'
        )
        self.inline_query_placeholder: str | None = data.get(
            'inline_query_placeholder'
        )
        self.needs_inline_query_location: bool | None = data.get(
            'needs_inline_query_location'
        )
        self.can_connect_to_business: bool | None = data.get(
            'can_connect_to_business'
        )
        self.has_main_web_app: bool | None = data.get('has_main_web_app')
        self.has_topics_enabled: bool | None = data.get('has_topics_enabled')
        self.allows_users_to_create_topics: bool | None = data.get(
            'allows_users_to_create_topics'
        )
        self.has_topic_sidebar: bool | None = data.get('has_topic_sidebar')
        self.can_manage_bots: bool | None = data.get('can_manage_bots')
        self.supports_join_request_queries: bool | None = data.get(
            'supports_join_request_queries'
        )
