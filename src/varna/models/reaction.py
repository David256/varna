"""Telegram reaction type models.

``ReactionType`` is a discriminated union: a reaction can be a regular
emoji, a custom emoji or a paid reaction. These classes build the
specialized payloads accepted by ``setMessageReaction`` and serialize them
through :meth:`to_dict`.

Reference: https://core.telegram.org/bots/api#reactiontype
"""

from __future__ import annotations

from typing import Any


class VarnaReactionType:
    """Base class for every reaction type."""

    def to_dict(self) -> dict[str, Any]:
        """Serialize the reaction type to its Bot API JSON representation."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VarnaReactionType:
        """Build the matching specialized type from a raw API payload.

        Raises:
            ValueError: If ``data['type']`` is not a known reaction type.
        """
        reaction_type = data.get('type')
        if reaction_type == 'emoji':
            return VarnaReactionTypeEmoji(data['emoji'])
        if reaction_type == 'custom_emoji':
            return VarnaReactionTypeCustomEmoji(data['custom_emoji_id'])
        if reaction_type == 'paid':
            return VarnaReactionTypePaid()
        raise ValueError(f'unknown reaction type: {reaction_type!r}')

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'


class VarnaReactionTypeEmoji(VarnaReactionType):
    """A reaction based on a regular emoji."""

    def __init__(self, emoji: str) -> None:
        """Create an emoji reaction.

        Args:
            emoji: The reaction emoji.

        Raises:
            ValueError: If ``emoji`` is empty.
        """
        if not emoji:
            raise ValueError('emoji must not be empty')
        self.emoji = emoji

    def to_dict(self) -> dict[str, Any]:
        """Serialize to ``{'type': 'emoji', 'emoji': ...}``."""
        return {'type': 'emoji', 'emoji': self.emoji}


class VarnaReactionTypeCustomEmoji(VarnaReactionType):
    """A reaction based on a custom emoji."""

    def __init__(self, custom_emoji_id: str) -> None:
        """Create a custom emoji reaction.

        Args:
            custom_emoji_id: Custom emoji identifier.

        Raises:
            ValueError: If ``custom_emoji_id`` is empty.
        """
        if not custom_emoji_id:
            raise ValueError('custom_emoji_id must not be empty')
        self.custom_emoji_id = custom_emoji_id

    def to_dict(self) -> dict[str, Any]:
        """Serialize to ``{'type': 'custom_emoji', 'custom_emoji_id': ...}``."""
        return {
            'type': 'custom_emoji',
            'custom_emoji_id': self.custom_emoji_id,
        }


class VarnaReactionTypePaid(VarnaReactionType):
    """A paid reaction."""

    def to_dict(self) -> dict[str, Any]:
        """Serialize to ``{'type': 'paid'}``."""
        return {'type': 'paid'}


def emoji_reaction(emoji: str) -> VarnaReactionTypeEmoji:
    """Create an emoji reaction.

    Args:
        emoji: The reaction emoji.
    """
    return VarnaReactionTypeEmoji(emoji)


def custom_emoji_reaction(
    custom_emoji_id: str,
) -> VarnaReactionTypeCustomEmoji:
    """Create a custom emoji reaction.

    Args:
        custom_emoji_id: Custom emoji identifier.
    """
    return VarnaReactionTypeCustomEmoji(custom_emoji_id)


def paid_reaction() -> VarnaReactionTypePaid:
    """Create a paid reaction."""
    return VarnaReactionTypePaid()
