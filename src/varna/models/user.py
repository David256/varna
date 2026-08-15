"""Telegram user model.

See: https://core.telegram.org/bots/api#user
"""

from typing import Any, Optional

from .base import VarnaObject


class VarnaUser(VarnaObject):
    """Represents a Telegram user or bot."""

    def __init__(self, data: dict[str, Any]) -> None:
        super().__init__(data)

        # Required field.
        self.id: int = data['id']

        # Optional fields.
        self.is_bot: bool = data.get('is_bot', False)
        self.first_name: Optional[str] = data.get('first_name')
        self.last_name: Optional[str] = data.get('last_name')
        self.username: Optional[str] = data.get('username')
        self.language_code: Optional[str] = data.get('language_code')
        self.is_premium: Optional[bool] = data.get('is_premium')
        self.added_to_attachment_menu: Optional[bool] = data.get(
            'added_to_attachment_menu'
        )
        self.can_join_groups: Optional[bool] = data.get('can_join_groups')
        self.can_read_all_group_messages: Optional[bool] = data.get(
            'can_read_all_group_messages'
        )
        self.supports_inline_queries: Optional[bool] = data.get(
            'supports_inline_queries'
        )
        self.can_connect_to_business: Optional[bool] = data.get(
            'can_connect_to_business'
        )
        self.has_main_web_app: Optional[bool] = data.get('has_main_web_app')

    @property
    def full_name(self) -> str:
        """Return the user's full name (first name plus last name)."""
        if self.first_name and self.last_name:
            return f'{self.first_name} {self.last_name}'
        return self.first_name or str(self.id)

    @property
    def mention(self) -> str:
        """Return a text mention for the user.

        Prefers ``@username`` and falls back to the full name.
        """
        if self.username:
            return f'@{self.username}'
        return self.full_name

    def __str__(self) -> str:
        return self.full_name
