"""Telegram sticker set models.

See: https://core.telegram.org/bots/api#stickerset
See: https://core.telegram.org/bots/api#inputsticker
"""

from __future__ import annotations

from typing import Any, Optional

from varna._protocols import BotLike

from .base import VarnaObject
from .mask_position import VarnaMaskPosition
from .photo import VarnaPhotoSize
from .sticker import VarnaSticker


class VarnaStickerSet(VarnaObject):
    """Represents a sticker set.

    The ``stickers`` field is exposed as a list of :class:`VarnaSticker`
    objects, which can download their files when a bot is attached.
    """

    def __init__(
        self,
        data: dict[str, Any],
        bot: Optional[BotLike] = None,
    ) -> None:
        super().__init__(data)

        # Required fields.
        self.name: str = data['name']
        self.title: str = data['title']
        self.sticker_type: str = data['sticker_type']
        self.stickers: list[VarnaSticker] = [
            VarnaSticker(item, bot=bot) for item in data['stickers']
        ]

        # Optional fields.
        self.thumbnail: Optional[VarnaPhotoSize] = (
            VarnaPhotoSize(data['thumbnail'], bot=bot)
            if 'thumbnail' in data
            else None
        )

        # Object used to download sticker files. It must provide an async
        # ``get_file(file_id)`` method.
        self.bot: Optional[BotLike] = bot


class VarnaInputSticker:
    """Describes a sticker to be added to a sticker set.

    This is an input object: it is serialized to JSON when passed to
    :meth:`VarnaBot.create_new_sticker_set`,
    :meth:`VarnaBot.add_sticker_to_set` or
    :meth:`VarnaBot.replace_sticker_in_set`.

    ``sticker`` must be a ``file_id`` or an HTTP URL. To upload a local
    file first, use :meth:`VarnaBot.upload_sticker_file`.
    """

    def __init__(
        self,
        sticker: str,
        format: str,
        emoji_list: list[str],
        *,
        mask_position: Optional[VarnaMaskPosition] = None,
        keywords: Optional[list[str]] = None,
    ) -> None:
        """Create an input sticker.

        Args:
            sticker: A ``file_id`` or an HTTP URL for the sticker file.
            format: Sticker format, one of ``static``, ``animated`` or
                ``video``.
            emoji_list: List of 1-20 emoji associated with the sticker.
            mask_position: Position where the mask should be placed on
                faces. For ``mask`` stickers only.
            keywords: List of 0-20 search keywords for the sticker. For
                ``regular`` and ``custom_emoji`` stickers only.

        Raises:
            ValueError: If ``sticker``, ``format`` or ``emoji_list`` is
                empty, or if ``format`` is not a valid sticker format.
        """
        if not sticker:
            raise ValueError('sticker must not be empty')
        if format not in ('static', 'animated', 'video'):
            raise ValueError(
                "format must be 'static', 'animated' or 'video'"
            )
        if not emoji_list:
            raise ValueError('emoji_list must not be empty')

        self.sticker = sticker
        self.format = format
        self.emoji_list = list(emoji_list)
        self.mask_position = mask_position
        self.keywords = list(keywords) if keywords is not None else None

    def to_dict(self) -> dict[str, Any]:
        """Serialize the input sticker to its Bot API JSON representation."""
        data: dict[str, Any] = {
            'sticker': self.sticker,
            'format': self.format,
            'emoji_list': self.emoji_list,
        }
        if self.mask_position is not None:
            data['mask_position'] = (
                self.mask_position.to_dict()
                if hasattr(self.mask_position, 'to_dict')
                else self.mask_position
            )
        if self.keywords is not None:
            data['keywords'] = self.keywords
        return data

    def __repr__(self) -> str:
        return f'{type(self).__name__}({self.to_dict()!r})'
