"""Telegram chat member model.

See: https://core.telegram.org/bots/api#chatmember
"""

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .user import VarnaUser


class VarnaChatMember(VarnaObject):
    """Represents one member of a chat.

    A chat member can be one of several types (owner, administrator, member,
    restricted, left, or banned). The exact fields present depend on
    ``status``; fields from the other chat member types default to ``None``
    (or ``False`` for boolean flags).
    """

    STATUS_CREATOR = 'creator'
    STATUS_ADMINISTRATOR = 'administrator'
    STATUS_MEMBER = 'member'
    STATUS_RESTRICTED = 'restricted'
    STATUS_LEFT = 'left'
    STATUS_KICKED = 'kicked'

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.status: str = data['status']
        self.user: VarnaUser = VarnaUser(data['user'], bot=bot)

        # Optional fields shared by one or more chat member types.
        self.tag: Optional[str] = data.get('tag')
        self.custom_title: Optional[str] = data.get('custom_title')
        self.until_date: Optional[int] = data.get('until_date')

        # ChatMemberOwner / ChatMemberAdministrator flags.
        self.is_anonymous: bool = data.get('is_anonymous', False)

        # ChatMemberAdministrator flags.
        self.can_be_edited: bool = data.get('can_be_edited', False)
        self.can_manage_chat: bool = data.get('can_manage_chat', False)
        self.can_delete_messages: bool = data.get('can_delete_messages', False)
        self.can_manage_video_chats: bool = data.get(
            'can_manage_video_chats', False
        )
        self.can_restrict_members: bool = data.get(
            'can_restrict_members', False
        )
        self.can_promote_members: bool = data.get('can_promote_members', False)
        self.can_change_info: bool = data.get('can_change_info', False)
        self.can_invite_users: bool = data.get('can_invite_users', False)
        self.can_post_stories: bool = data.get('can_post_stories', False)
        self.can_edit_stories: bool = data.get('can_edit_stories', False)
        self.can_delete_stories: bool = data.get('can_delete_stories', False)
        self.can_post_messages: bool = data.get('can_post_messages', False)
        self.can_edit_messages: bool = data.get('can_edit_messages', False)
        self.can_pin_messages: bool = data.get('can_pin_messages', False)
        self.can_manage_topics: bool = data.get('can_manage_topics', False)
        self.can_manage_direct_messages: bool = data.get(
            'can_manage_direct_messages', False
        )
        self.can_manage_tags: bool = data.get('can_manage_tags', False)
        self.can_send_welcome_messages: bool = data.get(
            'can_send_welcome_messages', False
        )

        # ChatMemberRestricted flags.
        self.is_member: bool = data.get('is_member', False)
        self.can_send_messages: bool = data.get('can_send_messages', False)
        self.can_send_audios: bool = data.get('can_send_audios', False)
        self.can_send_documents: bool = data.get('can_send_documents', False)
        self.can_send_photos: bool = data.get('can_send_photos', False)
        self.can_send_videos: bool = data.get('can_send_videos', False)
        self.can_send_video_notes: bool = data.get(
            'can_send_video_notes', False
        )
        self.can_send_voice_notes: bool = data.get(
            'can_send_voice_notes', False
        )
        self.can_send_polls: bool = data.get('can_send_polls', False)
        self.can_send_other_messages: bool = data.get(
            'can_send_other_messages', False
        )
        self.can_add_web_page_previews: bool = data.get(
            'can_add_web_page_previews', False
        )
        self.can_react_to_messages: bool = data.get(
            'can_react_to_messages', False
        )
        self.can_edit_tag: bool = data.get('can_edit_tag', False)

    @property
    def is_creator(self) -> bool:
        """True if the member owns the chat."""
        return self.status == self.STATUS_CREATOR

    @property
    def is_administrator(self) -> bool:
        """True if the member is an administrator."""
        return self.status == self.STATUS_ADMINISTRATOR

    @property
    def is_regular_member(self) -> bool:
        """True if the member has no additional privileges or restrictions."""
        return self.status == self.STATUS_MEMBER

    @property
    def is_restricted(self) -> bool:
        """True if the member is under certain restrictions."""
        return self.status == self.STATUS_RESTRICTED

    @property
    def is_left(self) -> bool:
        """True if the member is not currently a member of the chat."""
        return self.status == self.STATUS_LEFT

    @property
    def is_kicked(self) -> bool:
        """True if the member was banned in the chat."""
        return self.status == self.STATUS_KICKED

    def __str__(self) -> str:
        return str(self.user)
