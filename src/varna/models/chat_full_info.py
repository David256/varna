"""Telegram ChatFullInfo model.

See: https://core.telegram.org/bots/api#chatfullinfo
"""

from typing import Any, Optional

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
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Fields specific to ChatFullInfo.
        self.accent_color_id: Optional[int] = data.get('accent_color_id')
        self.max_reaction_count: Optional[int] = data.get(
            'max_reaction_count'
        )
        self.photo: Optional[VarnaChatPhoto] = (
            VarnaChatPhoto(data['photo'], bot=bot)
            if 'photo' in data
            else None
        )
        self.active_usernames: Optional[list[str]] = data.get(
            'active_usernames'
        )
        self.birthdate: Optional[dict[str, Any]] = data.get('birthdate')
        self.business_intro: Optional[dict[str, Any]] = data.get(
            'business_intro'
        )
        self.business_location: Optional[dict[str, Any]] = data.get(
            'business_location'
        )
        self.business_opening_hours: Optional[dict[str, Any]] = data.get(
            'business_opening_hours'
        )
        self.personal_chat: Optional[VarnaChat] = (
            VarnaChat(data['personal_chat'])
            if 'personal_chat' in data
            else None
        )
        self.parent_chat: Optional[VarnaChat] = (
            VarnaChat(data['parent_chat'])
            if 'parent_chat' in data
            else None
        )
        self.available_reactions: Optional[list[dict[str, Any]]] = data.get(
            'available_reactions'
        )
        self.background_custom_emoji_id: Optional[str] = data.get(
            'background_custom_emoji_id'
        )
        self.profile_accent_color_id: Optional[int] = data.get(
            'profile_accent_color_id'
        )
        self.profile_background_custom_emoji_id: Optional[str] = data.get(
            'profile_background_custom_emoji_id'
        )
        self.emoji_status_custom_emoji_id: Optional[str] = data.get(
            'emoji_status_custom_emoji_id'
        )
        self.emoji_status_expiration_date: Optional[int] = data.get(
            'emoji_status_expiration_date'
        )
        self.bio: Optional[str] = data.get('bio')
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
        self.description: Optional[str] = data.get('description')
        self.invite_link: Optional[str] = data.get('invite_link')
        self.pinned_message: Optional[dict[str, Any]] = data.get(
            'pinned_message'
        )
        self.permissions: Optional[dict[str, Any]] = data.get('permissions')
        self.accepted_gift_types: Optional[dict[str, Any]] = data.get(
            'accepted_gift_types'
        )
        self.can_send_paid_media: bool = data.get(
            'can_send_paid_media', False
        )
        self.slow_mode_delay: Optional[int] = data.get('slow_mode_delay')
        self.unrestrict_boost_count: Optional[int] = data.get(
            'unrestrict_boost_count'
        )
        self.message_auto_delete_time: Optional[int] = data.get(
            'message_auto_delete_time'
        )
        self.has_aggressive_anti_spam_enabled: bool = data.get(
            'has_aggressive_anti_spam_enabled', False
        )
        self.has_hidden_members: bool = data.get('has_hidden_members', False)
        self.has_protected_content: bool = data.get(
            'has_protected_content', False
        )
        self.has_visible_history: bool = data.get(
            'has_visible_history', False
        )
        self.sticker_set_name: Optional[str] = data.get('sticker_set_name')
        self.can_set_sticker_set: bool = data.get(
            'can_set_sticker_set', False
        )
        self.custom_emoji_sticker_set_name: Optional[str] = data.get(
            'custom_emoji_sticker_set_name'
        )
        self.linked_chat_id: Optional[int] = data.get('linked_chat_id')
        self.location: Optional[dict[str, Any]] = data.get('location')
        self.rating: Optional[dict[str, Any]] = data.get('rating')
        self.first_profile_audio: Optional[dict[str, Any]] = data.get(
            'first_profile_audio'
        )
        self.unique_gift_colors: Optional[dict[str, Any]] = data.get(
            'unique_gift_colors'
        )
        self.paid_message_star_count: Optional[int] = data.get(
            'paid_message_star_count'
        )
        self.guard_bot: Optional[dict[str, Any]] = data.get('guard_bot')
        self.community: Optional[dict[str, Any]] = data.get('community')

        # Object used to download the chat photo.
        self.bot: Optional[BotLike] = bot
