"""Telegram ChatFullInfo model.

See: https://core.telegram.org/bots/api#chatfullinfo
"""

from typing import Any

from varna._protocols import BotLike

from .chat import VarnaChat
from .chat_photo import VarnaChatPhoto


class VarnaChatFullInfo(VarnaChat):
    """Represents full information about a chat.

    The ``getChat`` method returns a ``ChatFullInfo`` object, which extends
    the regular :class:`VarnaChat` with a large set of additional fields.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: BotLike | None = None,
    ) -> None:
        super().__init__(data)

        # Fields specific to ChatFullInfo.
        self.accent_color_id: int | None = data.get('accent_color_id')
        self.max_reaction_count: int | None = data.get('max_reaction_count')
        self.photo: VarnaChatPhoto | None = (
            VarnaChatPhoto(data['photo'], bot=bot) if 'photo' in data else None
        )
        self.active_usernames: list[str] | None = data.get('active_usernames')
        self.birthdate: dict[str, Any] | None = data.get('birthdate')
        self.business_intro: dict[str, Any] | None = data.get('business_intro')
        self.business_location: dict[str, Any] | None = data.get(
            'business_location'
        )
        self.business_opening_hours: dict[str, Any] | None = data.get(
            'business_opening_hours'
        )
        self.personal_chat: VarnaChat | None = (
            VarnaChat(data['personal_chat'])
            if 'personal_chat' in data
            else None
        )
        self.parent_chat: VarnaChat | None = (
            VarnaChat(data['parent_chat']) if 'parent_chat' in data else None
        )
        self.available_reactions: list[dict[str, Any]] | None = data.get(
            'available_reactions'
        )
        self.background_custom_emoji_id: str | None = data.get(
            'background_custom_emoji_id'
        )
        self.profile_accent_color_id: int | None = data.get(
            'profile_accent_color_id'
        )
        self.profile_background_custom_emoji_id: str | None = data.get(
            'profile_background_custom_emoji_id'
        )
        self.emoji_status_custom_emoji_id: str | None = data.get(
            'emoji_status_custom_emoji_id'
        )
        self.emoji_status_expiration_date: int | None = data.get(
            'emoji_status_expiration_date'
        )
        self.bio: str | None = data.get('bio')
        self.has_private_forwards: bool = data.get(
            'has_private_forwards', False
        )
        self.has_restricted_voice_and_video_messages: bool = data.get(
            'has_restricted_voice_and_video_messages', False
        )
        self.join_to_send_messages: bool = data.get(
            'join_to_send_messages', False
        )
        self.join_by_request: bool = data.get('join_by_request', False)
        self.description: str | None = data.get('description')
        self.invite_link: str | None = data.get('invite_link')
        self.pinned_message: dict[str, Any] | None = data.get('pinned_message')
        self.permissions: dict[str, Any] | None = data.get('permissions')
        self.accepted_gift_types: dict[str, Any] | None = data.get(
            'accepted_gift_types'
        )
        self.can_send_paid_media: bool = data.get('can_send_paid_media', False)
        self.slow_mode_delay: int | None = data.get('slow_mode_delay')
        self.unrestrict_boost_count: int | None = data.get(
            'unrestrict_boost_count'
        )
        self.message_auto_delete_time: int | None = data.get(
            'message_auto_delete_time'
        )
        self.has_aggressive_anti_spam_enabled: bool = data.get(
            'has_aggressive_anti_spam_enabled', False
        )
        self.has_hidden_members: bool = data.get('has_hidden_members', False)
        self.has_protected_content: bool = data.get(
            'has_protected_content', False
        )
        self.has_visible_history: bool = data.get('has_visible_history', False)
        self.sticker_set_name: str | None = data.get('sticker_set_name')
        self.can_set_sticker_set: bool = data.get('can_set_sticker_set', False)
        self.custom_emoji_sticker_set_name: str | None = data.get(
            'custom_emoji_sticker_set_name'
        )
        self.linked_chat_id: int | None = data.get('linked_chat_id')
        self.location: dict[str, Any] | None = data.get('location')
        self.rating: dict[str, Any] | None = data.get('rating')
        self.first_profile_audio: dict[str, Any] | None = data.get(
            'first_profile_audio'
        )
        self.unique_gift_colors: dict[str, Any] | None = data.get(
            'unique_gift_colors'
        )
        self.paid_message_star_count: int | None = data.get(
            'paid_message_star_count'
        )
        self.guard_bot: dict[str, Any] | None = data.get('guard_bot')
        self.community: dict[str, Any] | None = data.get('community')

        # Object used to download the chat photo.
        self.bot: BotLike | None = bot
