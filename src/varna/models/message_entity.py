"""Telegram message entity models.

Message entities describe the formatting and meaning of segments of a message
text (mentions, hashtags, commands, links, styling, etc.).

See: https://core.telegram.org/bots/api#messageentity
"""

from __future__ import annotations

from typing import Any, Iterator, Optional, Sequence, Union

from varna.command import VarnaCommand

from .base import VarnaObject
from .user import VarnaUser


def _extract_entity_text(
    text: Optional[str],
    offset: int,
    length: int,
) -> Optional[str]:
    """Extract an entity's text using UTF-16 code unit offsets.

    Telegram measures ``offset`` and ``length`` in UTF-16 code units, so a
    plain Python slice is wrong for text containing non-BMP characters (for
    example emoji). This helper slices on the UTF-16 encoded representation
    and falls back to a code-point slice when the text cannot be encoded.
    """
    if text is None:
        return None

    try:
        encoded = text.encode('utf-16-le')
    except UnicodeEncodeError:
        # Lone surrogates cannot be encoded; fall back to a plain slice.
        return text[offset:offset + length]

    start = offset * 2
    end = start + length * 2
    try:
        return encoded[start:end].decode('utf-16-le')
    except UnicodeDecodeError:
        return text[offset:offset + length]


class VarnaMessageEntity(VarnaObject):
    """Represents one entity in a message."""

    MENTION = 'mention'
    HASHTAG = 'hashtag'
    CASHTAG = 'cashtag'
    BOT_COMMAND = 'bot_command'
    URL = 'url'
    EMAIL = 'email'
    PHONE_NUMBER = 'phone_number'
    BOLD = 'bold'
    ITALIC = 'italic'
    UNDERLINE = 'underline'
    STRIKETHROUGH = 'strikethrough'
    SPOILER = 'spoiler'
    BLOCKQUOTE = 'blockquote'
    EXPANDABLE_BLOCKQUOTE = 'expandable_blockquote'
    CODE = 'code'
    PRE = 'pre'
    TEXT_LINK = 'text_link'
    TEXT_MENTION = 'text_mention'
    CUSTOM_EMOJI = 'custom_emoji'

    def __init__(
        self,
        data: dict[str, Any],
        *,
        text: Optional[str] = None,
    ) -> None:
        """Wrap one entity payload.

        Args:
            data: Raw JSON dictionary for the entity.
            text: The full message text, used to extract this entity's
                segment. Optional; ``entity.text`` is ``None`` without it.
        """
        super().__init__(data)

        # Required fields.
        self.type: str = data['type']
        self.offset: int = data['offset']
        self.length: int = data['length']

        # Optional fields.
        self.url: Optional[str] = data.get('url')
        self.language: Optional[str] = data.get('language')
        self.custom_emoji_id: Optional[str] = data.get('custom_emoji_id')
        self.user: Optional[VarnaUser] = (
            VarnaUser(data['user']) if 'user' in data else None
        )

        self._text: Optional[str] = text

    @property
    def text(self) -> Optional[str]:
        """Return the message text covered by this entity."""
        return _extract_entity_text(self._text, self.offset, self.length)

    @property
    def is_url(self) -> bool:
        """True for ``url`` entities."""
        return self.type == self.URL

    @property
    def is_text_link(self) -> bool:
        """True for ``text_link`` entities."""
        return self.type == self.TEXT_LINK

    @property
    def is_mention(self) -> bool:
        """True for ``mention`` entities."""
        return self.type == self.MENTION

    @property
    def is_text_mention(self) -> bool:
        """True for ``text_mention`` entities."""
        return self.type == self.TEXT_MENTION

    @property
    def is_hashtag(self) -> bool:
        """True for ``hashtag`` entities."""
        return self.type == self.HASHTAG

    @property
    def is_bot_command(self) -> bool:
        """True for ``bot_command`` entities."""
        return self.type == self.BOT_COMMAND

    def __repr__(self) -> str:
        return (
            f'{type(self).__name__}('
            f'type={self.type!r}, text={self.text!r}'
            f')'
        )


class VarnaMessageEntities:
    """A processed collection of :class:`VarnaMessageEntity` objects.

    The collection is iterable and indexable, and provides helpers to filter
    entities by type and to extract common values such as URLs, mentions and
    hashtags.
    """

    def __init__(
        self,
        entities: Optional[
            Sequence[Union[dict[str, Any], VarnaMessageEntity]]
        ] = None,
        *,
        text: Optional[str] = None,
    ) -> None:
        """Build a processed entity collection.

        Args:
            entities: Raw entity dictionaries or already-built
                :class:`VarnaMessageEntity` objects.
            text: The full message text used to extract each entity's
                segment.
        """
        self._entities: list[VarnaMessageEntity] = []
        for entity in entities or []:
            if isinstance(entity, VarnaMessageEntity):
                self._entities.append(entity)
            else:
                self._entities.append(
                    VarnaMessageEntity(entity, text=text)
                )

    def __iter__(self) -> Iterator[VarnaMessageEntity]:
        return iter(self._entities)

    def __len__(self) -> int:
        return len(self._entities)

    def __getitem__(
        self,
        index: Union[int, slice],
    ) -> Union[VarnaMessageEntity, list[VarnaMessageEntity]]:
        return self._entities[index]

    def __bool__(self) -> bool:
        return bool(self._entities)

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self._entities!r})'

    def of_type(self, entity_type: str) -> list[VarnaMessageEntity]:
        """Return every entity of the given type."""
        return [
            entity for entity in self._entities
            if entity.type == entity_type
        ]

    @property
    def urls(self) -> list[str]:
        """Return every URL (``url`` and ``text_link`` entities)."""
        urls: list[str] = []
        for entity in self._entities:
            if entity.type == VarnaMessageEntity.URL:
                if entity.text:
                    urls.append(entity.text)
            elif entity.type == VarnaMessageEntity.TEXT_LINK:
                if entity.url:
                    urls.append(entity.url)
        return urls

    @property
    def text_links(self) -> list[tuple[str, str]]:
        """Return ``(anchor_text, url)`` pairs for ``text_link`` entities."""
        return [
            (entity.text or '', entity.url or '')
            for entity in self.of_type(VarnaMessageEntity.TEXT_LINK)
        ]

    @property
    def mentions(self) -> list[str]:
        """Return mentioned usernames (and names for ``text_mention``).

        ``mention`` entities yield the username without the leading ``@``;
        ``text_mention`` entities yield the visible text.
        """
        mentions: list[str] = []
        for entity in self._entities:
            if entity.type == VarnaMessageEntity.MENTION and entity.text:
                mentions.append(entity.text.lstrip('@'))
            elif (
                entity.type == VarnaMessageEntity.TEXT_MENTION
                and entity.text
            ):
                mentions.append(entity.text)
        return mentions

    @property
    def hashtags(self) -> list[str]:
        """Return hashtag texts without the leading ``#``."""
        return [
            entity.text[1:]
            for entity in self.of_type(VarnaMessageEntity.HASHTAG)
            if entity.text
        ]

    @property
    def commands(self) -> list[VarnaCommand]:
        """Return parsed commands from ``bot_command`` entities."""
        commands: list[VarnaCommand] = []
        for entity in self.of_type(VarnaMessageEntity.BOT_COMMAND):
            command = VarnaCommand.from_text(entity.text)
            if command is not None:
                commands.append(command)
        return commands

    @property
    def emails(self) -> list[str]:
        """Return every email address found in the entities."""
        return [
            entity.text
            for entity in self.of_type(VarnaMessageEntity.EMAIL)
            if entity.text
        ]

    @property
    def phone_numbers(self) -> list[str]:
        """Return every phone number found in the entities."""
        return [
            entity.text
            for entity in self.of_type(VarnaMessageEntity.PHONE_NUMBER)
            if entity.text
        ]
